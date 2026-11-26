"""Appointment service: bookings, consultations and admin reports. Database: APPOINTMENT_DATABASE_URL.

Runs on its own port (default 8005):  uvicorn services.appointment_service.main:app --port 8005
Docs: served by the gateway (http://localhost:8000/docs), not by the service itself.
"""
from fastapi import Depends, FastAPI

from services.appointment_service.app import models  # noqa: F401
from services.appointment_service.app.routes import appointments, consultations, reports
from shared.dependencies import require_internal_key
from shared.exceptions import add_error_handlers

app = FastAPI(title="Appointment service", version="1.0.0",
              docs_url=None, redoc_url=None)  # docs are served by the gateway at /docs
add_error_handlers(app)

# every endpoint, public and /internal, only answers callers that know INTERNAL_API_KEY
secured = [Depends(require_internal_key)]
app.include_router(appointments.router, dependencies=secured)
app.include_router(consultations.router, dependencies=secured)
app.include_router(reports.router, dependencies=secured)


@app.get("/health", tags=["Health"], summary="Is this service up?")
def health():
    return {"status": "ok", "service": "appointment"}
