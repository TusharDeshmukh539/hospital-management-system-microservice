"""Auth service: accounts, login, (de)activation and the audit trail. Database: AUTH_DATABASE_URL (tables: users, audit_logs).

Runs on its own port (default 8001):  uvicorn services.auth_service.main:app --port 8001
Docs: served by the gateway (http://localhost:8000/docs), not by the service itself.
"""
from fastapi import Depends, FastAPI

from services.auth_service.app import models  # noqa: F401
from services.auth_service.app.routes import audit, auth, internal, users
from shared.dependencies import require_internal_key
from shared.exceptions import add_error_handlers

app = FastAPI(title="Auth service", version="1.0.0",
              docs_url=None, redoc_url=None)  # docs are served by the gateway at /docs
add_error_handlers(app)

# every endpoint, public and /internal, only answers callers that know INTERNAL_API_KEY
secured = [Depends(require_internal_key)]
app.include_router(auth.router, dependencies=secured)
app.include_router(users.router, dependencies=secured)
app.include_router(audit.router, dependencies=secured)
app.include_router(internal.router, dependencies=secured)
app.include_router(internal.audit_router, dependencies=secured)


@app.get("/health", tags=["Health"], summary="Is this service up?")
def health():
    return {"status": "ok", "service": "auth"}
