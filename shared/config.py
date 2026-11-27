# http client for service calls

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

# avoid reusing closed connections
_http = httpx.Client(timeout=httpx.Timeout(10.0, connect=3.0), limits=httpx.Limits(keepalive_expiry=3.0))


def internal_headers() -> dict:
    return {"x-internal-key": settings.INTERNAL_API_KEY}


# blocking http call to another service
def call(service: str, method: str, path: str, json=None, params=None):
    try:
        response = _http.request(method, SERVICE_URLS[service] + path, json=json, params=params,
                                 headers=internal_headers())
    except httpx.RequestError:  # service unreachable or timed out
        raise ServiceUnavailableError(f"The {service} service is not reachable")
    if response.status_code >= 400:
        detail = response.json().get("detail") if response.content else None
        raise ERROR_BY_STATUS.get(response.status_code, ServiceUnavailableError)(
            detail if isinstance(detail, str) else None)
    return response.json() if response.content else None
