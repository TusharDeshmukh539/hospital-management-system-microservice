import importlib, os, socket, tempfile, threading, time
import httpx, pytest, uvicorn  
from services.auth_service.app.repositories import user_repo  
from shared.rate_limit import login_limiter  
from shared.security import hash_password  

tmp = tempfile.mkdtemp(prefix="hospital-tests-")
NAMES = ("AUTH", "DOCTOR", "PATIENT", "SCHEDULE", "APPOINTMENT")
PORTS = {}
for n in NAMES + ("GATEWAY",):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); PORTS[n] = s.getsockname()[1]
for n in NAMES:
    os.environ[f"{n}_DATABASE_URL"] = f"sqlite:///{tmp}/{n.lower()}.db"
    os.environ[f"{n}_SERVICE_URL"] = f"http://127.0.0.1:{PORTS[n]}"
os.environ.update(JWT_SECRET_KEY="test-secret", INTERNAL_API_KEY="test-key", BCRYPT_ROUNDS="4", START_SERVICES="false")
APPS = {n: importlib.import_module(f"services.{n.lower()}_service.main").app for n in NAMES}
APPS["GATEWAY"] = importlib.import_module("gateway.main").app
DBS = [importlib.import_module(f"services.{n.lower()}_service.app.database") for n in NAMES]


@pytest.fixture(scope="session", autouse=True)
def servers():
    for d in DBS:
        d.Base.metadata.create_all(d.engine)
    srv = [uvicorn.Server(uvicorn.Config(a, host="127.0.0.1", port=PORTS[n], log_level="warning")) for n, a in APPS.items()]
    for s in srv:
        threading.Thread(target=s.run, daemon=True).start()
    end = time.time() + 20
    while not all(s.started for s in srv):
        assert time.time() < end, "services did not start"; time.sleep(0.05)
    yield
    for s in srv:
        s.should_exit = True

@pytest.fixture(autouse=True)
def clean():
    login_limiter.reset()
    for d in DBS:
        with d.SessionLocal() as db:
            for t in reversed(d.Base.metadata.sorted_tables):
                db.execute(t.delete())
            db.commit()

@pytest.fixture
def c(servers):
    with httpx.Client(base_url=f"http://127.0.0.1:{PORTS['GATEWAY']}", timeout=30) as cl:
        yield cl
def login(c, email, pw):
    r = c.post("/auth/login", data={"username": email, "password": pw})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

@pytest.fixture
def admin(c):
    with DBS[0].SessionLocal() as db:
        user_repo.create(db, "admin@t.com", hash_password("Admin123"), "Admin", None, "ADMIN"); db.commit()
    return login(c, "admin@t.com", "Admin123")

@pytest.fixture
def doctor(c, admin):
    sid = c.post("/specialities", json={"name": "Cardio"}, headers=admin).json()["id"]
    r = c.post("/doctors", headers=admin, json=dict(email="d@t.com", password="Password123", full_name="Dr Who", speciality_id=sid,
               registration_no="REG1", qualification="MD", experience_years=5, consultation_fee="50.00"))
    return {"id": r.json()["id"], "sid": sid, "h": login(c, "d@t.com", "Password123")}

@pytest.fixture
def patient(c):
    assert c.post("/auth/register", json=dict(email="p@t.com", password="Password123", full_name="Pat One")).status_code == 201
    return login(c, "p@t.com", "Password123")
