# patient service app

from fastapi import Depends, FastAPI

from services.patient_service.app import models  # noqa: F401
from services.patient_service.app.routes import internal, patients
from shared.dependencies import require_internal_key
from shared.exceptions import add_error_handlers

app = FastAPI(title="Patient service", version="1.0.0",
              docs_url=None, redoc_url=None)  # docs served by gateway only
add_error_handlers(app)

# all endpoints need internal key
secured = [Depends(require_internal_key)]
app.include_router(patients.router, dependencies=secured)
app.include_router(internal.router, dependencies=secured)


@app.get("/health", tags=["Health"], summary="Is this service up?")
def health():
    return {"status": "ok", "service": "patient"}
