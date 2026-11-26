"""How one microservice calls another: plain HTTP to the other service's own address.

`SERVICE_URLS` comes from the *_SERVICE_URL settings. Every call carries the secret `x-internal-key`,
and the other service's errors come back as our own exceptions (so a 404 over there is a NotFoundError here).
"""
import httpx

from shared.config import settings
from shared.exceptions import ERROR_BY_STATUS, ServiceUnavailableError

SERVICE_URLS = {
    "auth": settings.AUTH_SERVICE_URL,
    "doctor": settings.DOCTOR_SERVICE_URL,
    "patient": settings.PATIENT_SERVICE_URL,
    "schedule": settings.SCHEDULE_SERVICE_URL,
    "appointment": settings.APPOINTMENT_SERVICE_URL,
}

# keepalive_expiry is shorter than uvicorn's 5 s keep-alive, so we never reuse a connection the server just closed
_http = httpx.Client(timeout=httpx.Timeout(10.0, connect=3.0), limits=httpx.Limits(keepalive_expiry=3.0))


def internal_headers() -> dict:
    return {"x-internal-key": settings.INTERNAL_API_KEY}


def call(service: str, method: str, path: str, json=None, params=None):
    """Our endpoints are plain `def` (they run in a worker thread), so a normal blocking HTTP call is fine."""
    try:
        response = _http.request(method, SERVICE_URLS[service] + path, json=json, params=params,
                                 headers=internal_headers())
    except httpx.RequestError:  # not running, refused, timed out ...
        raise ServiceUnavailableError(f"The {service} service is not reachable")
    if response.status_code >= 400:
        detail = response.json().get("detail") if response.content else None
        raise ERROR_BY_STATUS.get(response.status_code, ServiceUnavailableError)(
            detail if isinstance(detail, str) else None)
    return response.json() if response.content else None
