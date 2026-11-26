import json
import re
from contextlib import asynccontextmanager
 
import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
 
from gateway.supervisor import start_services, stop_services
from shared.client import SERVICE_URLS, internal_headers
from shared.config import settings
from shared.exceptions import NotFoundError, ServiceUnavailableError, UnauthorizedError, add_error_handlers
from shared.security import decode_access_token
 
# URL -> owning service (first match wins). /internal/... is deliberately not listed.
ROUTES = [
    (r"^/doctors/me/(availability|slots)(/|$)", "schedule"),
    (r"^/doctors/[^/]+/slots$", "schedule"),
    (r"^/slots(/|$)", "schedule"),
    (r"^/(doctors|specialities)(/|$)", "doctor"),
    (r"^/(auth|users|audit-logs)(/|$)", "auth"),
    (r"^/patients(/|$)", "patient"),
    (r"^/(appointments|consultations)(/|$)", "appointment"),
    (r"^/admin/reports(/|$)", "appointment"),
]
PUBLIC = {("POST", "/auth/register"), ("POST", "/auth/login")}  # no token needed
 
 
@asynccontextmanager
async def lifespan(app: FastAPI):
    processes = await start_services() if settings.START_SERVICES else {}
    # keepalive_expiry is shorter than uvicorn's 5 s keep-alive, so we never reuse a connection the service just closed
    app.state.http = httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=3.0),
                                       limits=httpx.Limits(keepalive_expiry=3.0))
    yield
    await app.state.http.aclose()
    stop_services(processes)
 
 
app = FastAPI(title="Hospital Appointment Management API (gateway)", version="1.0.0", lifespan=lifespan,
              docs_url=None, redoc_url=None, openapi_url=None)  # the one Swagger page is served below at /docs
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
add_error_handlers(app)
 
 
async def send(request: Request, service: str, method: str, url: str, headers: dict | None = None,
               body: bytes | None = None) -> httpx.Response:
    """One real HTTP request to a service. If the service is down the client gets a clean 503."""
    try:
        return await request.app.state.http.request(method, SERVICE_URLS[service] + url,
                                                    headers={**(headers or {}), **internal_headers()}, content=body)
    except httpx.RequestError:
        raise ServiceUnavailableError(f"The {service} service is not reachable")
 
 
async def authenticate(request: Request) -> dict:
    """Valid JWT + account still active in the auth service -> {"id": ..., "role": ...}."""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise UnauthorizedError()
    try:
        user_id = int(decode_access_token(token)["sub"])
    except (KeyError, ValueError):
        raise UnauthorizedError("Invalid or expired token")
    response = await send(request, "auth", "GET", f"/internal/users/{user_id}")
    if response.status_code == 404:
        raise UnauthorizedError("Invalid or expired token")
    if response.status_code != 200:
        raise ServiceUnavailableError()
    user = response.json()
    if not user["is_active"]:
        raise UnauthorizedError("Invalid or expired token")
    return user
 
 
# ---------------------------------------------------------------- Swagger (one page, one dropdown, one token)
DOCS = {"auth": "Auth API", "doctor": "Doctor API", "patient": "Patient API", "schedule": "Schedule API",
        "appointment": "Appointment API"}
HIDDEN_PREFIXES = ("/internal", "/health")  # service-to-service / ops endpoints: never shown to users
BEARER = "BearerAuth"
 
 
def public_schema(schema: dict, service: str) -> dict:
    """A service's OpenAPI document as users should see it: no /internal or /health endpoints, no internal-key or
    identity headers, and a single security scheme: the JWT access token (HTTP Bearer)."""
    schema["paths"] = {p: ops for p, ops in schema.get("paths", {}).items() if not p.startswith(HIDDEN_PREFIXES)}
    schema["servers"] = [{"url": "/"}]  # "Try it out" calls this gateway, never a service port
    schema.setdefault("components", {})["securitySchemes"] = {
        BEARER: {"type": "http", "scheme": "bearer", "bearerFormat": "JWT",
                 "description": "Paste the access_token returned by POST /auth/login (Auth API)."}}
    for path, operations in schema["paths"].items():
        for method, operation in operations.items():
            if not isinstance(operation, dict):
                continue
            if (method.upper(), path.rstrip("/")) in PUBLIC:
                operation.pop("security", None)
            else:
                operation["security"] = [{BEARER: []}]
    schema["info"]["title"] = DOCS[service]
    schema["info"].pop("description", None)
    return schema
 
 
# StandaloneLayout + the standalone preset are what give the "Select a definition" dropdown
SWAGGER_HTML = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Hospital Appointment Management API</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui.css">
</head>
<body>
<div id="swagger-ui"></div>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui-bundle.js"></script>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui-standalone-preset.js"></script>
<script>
window.ui = SwaggerUIBundle({
  urls: __URLS__,
  "urls.primaryName": __PRIMARY__,
  dom_id: "#swagger-ui",
  deepLinking: true,
  persistAuthorization: true,
  displayRequestDuration: true,
  presets: [SwaggerUIBundle.presets.apis, SwaggerUIStandalonePreset],
  plugins: [SwaggerUIBundle.plugins.DownloadUrl],
  layout: "StandaloneLayout"
});
</script>
</body>
</html>"""
 
 
@app.get("/docs", include_in_schema=False)
def swagger_ui() -> HTMLResponse:
    urls = [{"url": f"/swagger/{name}/openapi.json", "name": title} for name, title in DOCS.items()]
    return HTMLResponse(SWAGGER_HTML.replace("__URLS__", json.dumps(urls)).replace("__PRIMARY__", json.dumps(DOCS["auth"])))
 
 
@app.get("/swagger/{name}/openapi.json", include_in_schema=False)
async def service_schema(request: Request, name: str):
    if name not in DOCS:
        raise NotFoundError("Not found")
    try:
        response = await request.app.state.http.get(SERVICE_URLS[name] + "/openapi.json")
    except httpx.RequestError:
        raise ServiceUnavailableError(f"The {name} service is not reachable")
    if response.status_code != 200:
        raise ServiceUnavailableError()
    return JSONResponse(public_schema(response.json(), name))
 
 
@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok", "service": "gateway"}
 
 
@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
async def proxy(request: Request, path: str):
    path = "/" + path
    service = next((name for pattern, name in ROUTES if re.match(pattern, path)), None)
    if service is None:
        raise NotFoundError("Not found")
 
    headers = {}  # only these headers are forwarded, so clients cannot fake the identity ones
    if "content-type" in request.headers:
        headers["content-type"] = request.headers["content-type"]
    if (request.method, path.rstrip("/")) not in PUBLIC:
        user = await authenticate(request)
        headers["x-user-id"], headers["x-user-role"] = str(user["id"]), user["role"]
 
    url = path + (f"?{request.url.query}" if request.url.query else "")
    response = await send(request, service, request.method, url, headers, await request.body())
    return Response(response.content, status_code=response.status_code,
                    media_type=response.headers.get("content-type"))