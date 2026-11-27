# caller identity and role checks

import hmac
from dataclasses import dataclass

from fastapi import Depends, Request

from shared.config import settings
from shared.exceptions import ForbiddenError, UnauthorizedError


@dataclass
class CurrentUser:
    id: int
    role: str


# only callers with internal key
def require_internal_key(request: Request) -> None:
    key = request.headers.get("x-internal-key", "")
    if not key or not hmac.compare_digest(key.encode(), settings.INTERNAL_API_KEY.encode()):
        raise ForbiddenError("Invalid internal key")


def get_current_user(request: Request) -> CurrentUser:
    user_id, role = request.headers.get("x-user-id"), request.headers.get("x-user-role")
    if not user_id or not role or not user_id.isdigit():
        raise UnauthorizedError()
    return CurrentUser(id=int(user_id), role=role)


def require_role(*roles):
    def checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise ForbiddenError()
        return user

    return checker
