from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.entities import User, UserRole
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.services.task_assignment_service import TaskAssignmentService

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskResponse])
def list_tasks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = TaskAssignmentService(db)
    return service.list_tasks(current_user)


@router.post("", response_model=TaskResponse)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.admin)),
):
    service = TaskAssignmentService(db)
    return service.create_task(payload, current_user)


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    service = TaskAssignmentService(db)
    return service.update_task(task_id, payload)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    service = TaskAssignmentService(db)
    return service.delete_task(task_id)
