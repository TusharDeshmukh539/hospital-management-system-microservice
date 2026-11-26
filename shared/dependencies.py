"""Who is calling a service?

* The gateway checks the JWT and forwards the result in `x-user-id` / `x-user-role`.
* Every service endpoint (public ones and /internal/*) also requires the secret `x-internal-key`, because the
  services listen on their own ports: only the gateway and the other services know the key, so nobody else
  can reach a service directly or fake the two identity headers.

These headers are read straight from the request, so they are NOT part of any OpenAPI schema: the Swagger page
at the gateway (/docs) only ever asks for one thing, the JWT access token (HTTP Bearer).
"""
import hmac
from dataclasses import dataclass

from fastapi import Depends, Request

from shared.config import settings
from shared.exceptions import ForbiddenError, UnauthorizedError


@dataclass
class CurrentUser:
    id: int
    role: str


def require_internal_key(request: Request) -> None:
    """Put on every router of a service: only callers that know INTERNAL_API_KEY get in."""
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
