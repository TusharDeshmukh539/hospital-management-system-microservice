# auth service app

from fastapi import Depends, FastAPI

from services.auth_service.app import models  # noqa: F401
from services.auth_service.app.routes import audit, auth, internal, users
from shared.dependencies import require_internal_key
from shared.exceptions import add_error_handlers

app = FastAPI(title="Auth service", version="1.0.0",
              docs_url=None, redoc_url=None)  # docs served by gateway only
add_error_handlers(app)

# all endpoints need internal key
secured = [Depends(require_internal_key)]
app.include_router(auth.router, dependencies=secured)
app.include_router(users.router, dependencies=secured)
app.include_router(audit.router, dependencies=secured)
app.include_router(internal.router, dependencies=secured)
app.include_router(internal.audit_router, dependencies=secured)


@app.get("/health", tags=["Health"], summary="Is this service up?")
def health():
    return {"status": "ok", "service": "auth"}
