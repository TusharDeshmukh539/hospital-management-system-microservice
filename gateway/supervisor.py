"""Starts the five microservices when the gateway starts, so `uvicorn gateway.main:app` is all you need to run.

Every service still runs as its own uvicorn process on its own port and the gateway still reaches it over HTTP.
Nothing from services/ is imported here (only module names as text), and a service that is already running on its
port (for example started in its own terminal or container) is reused instead of started a second time.
Set START_SERVICES=false when you run the services yourself.
"""
import asyncio
import logging
import subprocess
import sys
import time
from urllib.parse import urlparse

import httpx

from shared.client import SERVICE_URLS

log = logging.getLogger("uvicorn.error")

APPS = {
    "auth": "services.auth_service.main:app",
    "doctor": "services.doctor_service.main:app",
    "patient": "services.patient_service.main:app",
    "schedule": "services.schedule_service.main:app",
    "appointment": "services.appointment_service.main:app",
}
STARTUP_SECONDS = 40


async def _is_up(http: httpx.AsyncClient, name: str) -> bool:
    try:
        response = await http.get(SERVICE_URLS[name] + "/health", timeout=1)
        return response.status_code == 200 and response.json().get("service") == name
    except (httpx.RequestError, ValueError):
        return False


def stop_services(processes: dict) -> None:
    for process in processes.values():
        process.terminate()
    for name, process in processes.items():
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
        log.info("%s service stopped", name)


async def start_services() -> dict:
    """Start every service that is not already running; return the processes we started."""
    processes: dict = {}
    async with httpx.AsyncClient() as http:
        for name, target in APPS.items():
            if await _is_up(http, name):
                log.info("%s service already running at %s, using it", name, SERVICE_URLS[name])
                continue
            url = urlparse(SERVICE_URLS[name])
            if url.hostname not in ("localhost", "127.0.0.1"):
                log.warning("%s service is not running and %s is not local: start it there yourself", name, url.netloc)
                continue
            log.info("starting %s service on port %s", name, url.port)
            processes[name] = subprocess.Popen([sys.executable, "-m", "uvicorn", target, "--port", str(url.port)])

        pending, deadline = set(processes), time.monotonic() + STARTUP_SECONDS
        while pending:
            for name in sorted(pending):
                if processes[name].poll() is not None:
                    stop_services(processes)
                    raise RuntimeError(f"The {name} service stopped right after starting (exit code "
                                       f"{processes[name].returncode}). Its error is printed above.")
                if await _is_up(http, name):
                    pending.discard(name)
            if pending and time.monotonic() > deadline:
                stop_services(processes)
                raise RuntimeError(f"These services did not start within {STARTUP_SECONDS} seconds: {sorted(pending)}")
            if pending:
                await asyncio.sleep(0.3)
    return processes
