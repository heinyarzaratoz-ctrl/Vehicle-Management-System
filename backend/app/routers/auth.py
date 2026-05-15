import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.rate_limit import rate_limit
from app.core.security import create_access_token, get_password_hash, verify_password
from app.deps import get_current_user
from app.db.session import get_db
from app.models.entities import DriverProfile, DriverType, User, UserDeviceToken, UserRole
from app.schemas.auth import DeviceTokenRequest, LoginRequest, RegisterRequest, TokenResponse, UserResponse


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse)
@rate_limit(settings.auth_rate_limit)
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    if not settings.allow_public_registration:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Public registration is disabled")
    if payload.role != UserRole.driver:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only driver registration is allowed")

    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    employee_id = payload.employee_id or f"USR-{uuid.uuid4().hex[:12].upper()}"
    if db.query(User).filter(User.employee_id == employee_id).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User ID already registered")

    user = User(
        employee_id=employee_id,
        full_name=payload.full_name,
        department=payload.department,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.flush()

    if payload.role == UserRole.driver:
        db.add(
            DriverProfile(
                user_id=user.id,
                driver_type=payload.driver_type or DriverType.staff,
                phone_number=payload.phone_number,
                license_number=payload.license_number,
            )
        )

    db.commit()
    db.refresh(user)
    return user

@router.post("/login", response_model=TokenResponse)
@rate_limit(settings.auth_rate_limit)
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.email == payload.email).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is inactive")

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        token_type="bearer"
    )


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/device-token")
def register_device_token(
    payload: DeviceTokenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(UserDeviceToken).filter(UserDeviceToken.token == payload.token).first()
    if existing:
        existing.user_id = current_user.id
        existing.platform = payload.platform
        existing.is_active = True
    else:
        db.add(
            UserDeviceToken(
                user_id=current_user.id,
                token=payload.token,
                platform=payload.platform,
                is_active=True,
            )
        )
    db.commit()
    return {"status": "ok"}
