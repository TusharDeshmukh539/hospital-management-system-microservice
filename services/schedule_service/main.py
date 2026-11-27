# schedule service app

from fastapi import Depends, FastAPI

from services.schedule_service.app import models  # noqa: F401
from services.schedule_service.app.routes import availability, internal, slots
from shared.dependencies import require_internal_key
from shared.exceptions import add_error_handlers

app = FastAPI(title="Schedule service", version="1.0.0",
              docs_url=None, redoc_url=None)  # docs served by gateway only
add_error_handlers(app)

# all endpoints need internal key
secured = [Depends(require_internal_key)]
app.include_router(availability.router, dependencies=secured)
app.include_router(slots.router, dependencies=secured)
app.include_router(internal.router, dependencies=secured)


@app.get("/health", tags=["Health"], summary="Is this service up?")
def health():
    return {"status": "ok", "service": "schedule"}
