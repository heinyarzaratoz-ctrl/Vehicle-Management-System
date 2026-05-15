from collections.abc import Callable
from typing import TypeVar

from app.core.config import settings

F = TypeVar("F", bound=Callable)

try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.middleware import SlowAPIMiddleware
    from slowapi.util import get_remote_address
except ImportError:
    SLOWAPI_AVAILABLE = False
    limiter = None
    rate_limit_exceeded_handler = None
    RateLimitExceeded = None
    SlowAPIMiddleware = None
else:
    SLOWAPI_AVAILABLE = True
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[settings.default_rate_limit] if settings.rate_limit_enabled else [],
    )
    rate_limit_exceeded_handler = _rate_limit_exceeded_handler


def rate_limit(limit: str) -> Callable[[F], F]:
    if not settings.rate_limit_enabled or not SLOWAPI_AVAILABLE or limiter is None:
        return lambda function: function
    return limiter.limit(limit)
