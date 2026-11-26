"""Doctor service: specialities and doctor profiles. Database: DOCTOR_DATABASE_URL.

Runs on its own port (default 8002):  uvicorn services.doctor_service.main:app --port 8002
Docs: served by the gateway (http://localhost:8000/docs), not by the service itself.
"""
from fastapi import Depends, FastAPI

from services.doctor_service.app import models  # noqa: F401
from services.doctor_service.app.routes import doctors, internal, specialities
from shared.dependencies import require_internal_key
from shared.exceptions import add_error_handlers

app = FastAPI(title="Doctor service", version="1.0.0",
              docs_url=None, redoc_url=None)  # docs are served by the gateway at /docs
add_error_handlers(app)

# every endpoint, public and /internal, only answers callers that know INTERNAL_API_KEY
secured = [Depends(require_internal_key)]
app.include_router(specialities.router, dependencies=secured)
app.include_router(doctors.router, dependencies=secured)
app.include_router(internal.router, dependencies=secured)


@app.get("/health", tags=["Health"], summary="Is this service up?")
def health():
    return {"status": "ok", "service": "doctor"}
