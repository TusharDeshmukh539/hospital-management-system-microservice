import asyncio, runpy, sys
from unittest.mock import MagicMock
from datetime import date, timedelta
import httpx, pytest
from gateway import supervisor
from shared import client as svc, security
from shared.exceptions import ServiceUnavailableError
DAY = date.today() + timedelta(days=7)
PAST = str(date.today() - timedelta(days=1))
AV = dict(weekday=DAY.weekday(), start_time="09:00:00", end_time="10:00:00", slot_minutes=20)

def check(c, rows):  # rows: (method, path, headers, expected_status, request kwargs)
    for m, p, h, code, *kw in rows:
        r = c.request(m, p, headers=h, **(kw[0] if kw else {}))
        assert r.status_code == code, f"{m} {p} -> {r.status_code} {r.text}"
def slots(c, doctor):  # 3 free slots for one day
    check(c, [("POST", "/doctors/me/availability", doctor["h"], 201, {"json": AV}),
              ("POST", "/doctors/me/slots/generate", doctor["h"], 200, {"json": dict(from_date=str(DAY), to_date=str(DAY))})])
    return [s["id"] for s in c.get("/doctors/me/slots", headers=doctor["h"], params={"date": str(DAY)}).json()]
book = lambda c, patient, sid: c.post("/appointments", headers=patient, json={"slot_id": sid, "reason": "Checkup"})

def test_register_login_and_audit(c, admin, patient):
    reg = dict(email="x@t.com", password="Password123", full_name="Dup")
    check(c, [("POST", "/auth/register", None, 201, {"json": reg}), ("POST", "/auth/register", None, 409, {"json": reg}),
              ("POST", "/auth/register", None, 422, {"json": {**reg, "email": "y@t.com", "password": "onlyletters"}}),
              ("POST", "/auth/login", None, 401, {"data": {"username": "p@t.com", "password": "wrong"}}),
              ("POST", "/auth/login", None, 401, {"data": {"username": "none@t.com", "password": "Password123"}}),
              ("GET", "/audit-logs", admin, 200, {"params": {"page": 1, "size": 5, "order": "asc"}}),
              ("GET", "/audit-logs", patient, 403)])
    assert c.get("/audit-logs", headers=admin).json()["total"] >= 2
    codes = [c.post("/auth/login", data={"username": "p@t.com", "password": "bad"}).status_code for _ in range(7)]
    assert codes[0] == 401 and codes[-1] == 429  # login rate limit

def test_deactivate_and_activate_user(c, admin, patient):
    uid = security.decode_access_token(patient["Authorization"].split()[1])["sub"]
    check(c, [("PATCH", f"/users/{uid}/deactivate", patient, 403), ("PATCH", f"/users/{uid}/deactivate", admin, 200),
              ("GET", "/patients/me", patient, 401),
              ("POST", "/auth/login", None, 403, {"data": {"username": "p@t.com", "password": "Password123"}}),
              ("PATCH", f"/users/{uid}/activate", admin, 200), ("GET", "/patients/me", patient, 200),
              ("PATCH", "/users/9999/activate", admin, 404), ("PATCH", "/users/9999/deactivate", admin, 404)])

def test_gateway_routing_and_docs(c, admin):
    assert c.get("/health").json()["service"] == "gateway" and c.get("/docs").status_code == 200
    schema = c.get("/swagger/auth/openapi.json").json()
    assert schema["paths"] and not any(p.startswith("/internal") for p in schema["paths"])
    check(c, [("GET", "/swagger/nope/openapi.json", None, 404), ("GET", "/unknown", admin, 404), ("GET", "/patients", None, 401),
              ("GET", "/patients", {"Authorization": "Bearer junk"}, 401), ("GET", "/patients", {"Authorization": "Basic abc"}, 401),
              ("GET", "/patients", admin, 200, {"params": {"sort_by": "full_name", "order": "desc", "page": 1, "size": 5}})])
    assert all(httpx.get(f"{svc.SERVICE_URLS[n]}/internal/users/1").status_code == 403 for n in ("auth",))

def test_specialities(c, admin, doctor, patient):
    sid = c.post("/specialities", json={"name": "Skin"}, headers=admin).json()["id"]
    check(c, [("POST", "/specialities", admin, 409, {"json": {"name": "Cardio"}}), ("POST", "/specialities", patient, 403, {"json": {"name": "Zz"}}),
              ("PUT", f"/specialities/{sid}", admin, 200, {"json": {"name": "Derm"}}), ("PUT", f"/specialities/{sid}", admin, 409, {"json": {"name": "Cardio"}}),
              ("PUT", "/specialities/999", admin, 404, {"json": {"name": "Zz"}}), ("DELETE", f"/specialities/{doctor['sid']}", admin, 409),
              ("DELETE", f"/specialities/{sid}", admin, 204), ("DELETE", "/specialities/999", admin, 404),
              ("GET", "/specialities", patient, 200, {"params": {"sort_by": "name", "order": "desc"}})])
    assert c.get("/specialities", headers=patient).json()["total"] == 1

def test_doctors(c, admin, doctor, patient):
    d = dict(email="e@t.com", password="Password123", full_name="Dr Two", speciality_id=doctor["sid"], registration_no="R22",
             qualification="MD", experience_years=1, consultation_fee="1")
    check(c, [("POST", "/doctors", admin, 409, {"json": {**d, "email": "d@t.com"}}), ("POST", "/doctors", admin, 409, {"json": {**d, "registration_no": "REG1"}}),
              ("POST", "/doctors", admin, 404, {"json": {**d, "speciality_id": 999}}), ("POST", "/doctors", patient, 403, {"json": d}),
              ("POST", "/doctors", admin, 422, {"json": {**d, "password": "short"}}),
              ("GET", f"/doctors/{doctor['id']}", patient, 200), ("GET", "/doctors/999", patient, 404), ("GET", "/doctors/me", doctor["h"], 200),
              ("PUT", "/doctors/me", doctor["h"], 200, {"json": {"experience_years": 9, "consultation_fee": "75.00"}}),
              ("PUT", "/doctors/me", doctor["h"], 404, {"json": {"speciality_id": 999}}), ("GET", "/doctors/me", patient, 403),
              ("PUT", "/patients/me", patient, 200, {"json": {"full_name": "New Name", "phone": "9999999999"}}), ("PUT", "/patients/me", patient, 422, {"json": {"phone": "abc"}}),
              ("GET", "/patients/me", admin, 403), ("GET", "/patients", patient, 403), ("GET", "/patients", admin, 200, {"params": {"name": "New"}})])
    q = lambda **p: c.get("/doctors", headers=patient, params=p).json()["total"]
    assert q(name="who", speciality_id=doctor["sid"]) == 1 and q(name="zzz") == 0 and q(sort_by="experience_years", order="desc") == 1
    assert c.get("/doctors/me", headers=doctor["h"]).json()["experience_years"] == 9

def test_schedule(c, doctor, patient):
    h = doctor["h"]
    ids = slots(c, doctor)
    assert len(ids) == 3
    rng = lambda a, b: {"json": dict(from_date=str(a), to_date=str(b))}
    check(c, [("POST", "/doctors/me/availability", h, 422, {"json": {**AV, "end_time": "08:00:00"}}),
              ("POST", "/doctors/me/availability", h, 409, {"json": {**AV, "start_time": "09:30:00", "end_time": "11:00:00"}}),
              ("POST", "/doctors/me/slots/generate", h, 422, rng(DAY, PAST)), ("POST", "/doctors/me/slots/generate", h, 422, rng(DAY, DAY + timedelta(days=90))),
              ("GET", "/doctors/me/availability", h, 200), ("GET", f"/doctors/{doctor['id']}/slots", patient, 200, {"params": {"date": str(DAY)}}),
              ("PATCH", f"/slots/{ids[0]}/block", h, 200), ("PATCH", f"/slots/{ids[0]}/block", h, 409),
              ("PATCH", f"/slots/{ids[0]}/unblock", h, 200), ("PATCH", f"/slots/{ids[0]}/unblock", h, 409), ("PATCH", "/slots/999/block", h, 404)])
    assert c.post("/doctors/me/slots/generate", headers=h, json=rng(DAY, DAY)["json"]).json() == {"created": 0, "skipped": 3}
    assert book(c, patient, ids[1]).status_code == 201
    assert c.post("/doctors/me/slots/block-date", headers=h, json={"slot_date": str(DAY)}).json() == {"blocked": 2, "already_booked": 1}
    aid = c.get("/doctors/me/availability", headers=h).json()[0]["id"]
    check(c, [("DELETE", f"/doctors/me/availability/{aid}", h, 204), ("DELETE", f"/doctors/me/availability/{aid}", h, 404)])

def test_appointment_lifecycle(c, admin, doctor, patient):
    ids = slots(c, doctor)
    r = book(c, patient, ids[0]); assert r.status_code == 201, r.text
    aid, dh = r.json()["id"], doctor["h"]
    check(c, [("POST", "/appointments", patient, 409, {"json": {"slot_id": ids[0]}}), ("POST", "/appointments", patient, 404, {"json": {"slot_id": 9999}}),
              ("POST", "/appointments", dh, 403, {"json": {"slot_id": ids[1]}}), ("GET", "/appointments/me", patient, 200, {"params": {"status": "BOOKED"}}),
              ("GET", "/appointments/doctor", dh, 200, {"params": {"date": str(DAY)}}),
              ("PATCH", f"/appointments/{aid}/reschedule", patient, 404, {"json": {"new_slot_id": 9999}}),
              ("PATCH", f"/appointments/{aid}/status", patient, 403, {"json": {"status": "COMPLETED"}}),
              ("POST", f"/appointments/{aid}/consultation", dh, 409, {"json": {"diagnosis": "d", "prescription": "p"}})])
    assert c.patch(f"/appointments/{aid}/reschedule", headers=patient, json={"new_slot_id": ids[1]}).json()["slot_id"] == ids[1]
    assert c.get("/appointments/me", headers=patient).json()["total"] == 1
    assert c.patch(f"/appointments/{aid}/status", headers=dh, json={"status": "COMPLETED"}).json()["status"] == "COMPLETED"
    cons = {"diagnosis": "Flu", "prescription": "Rest", "notes": "n"}
    r = c.post(f"/appointments/{aid}/consultation", headers=dh, json=cons); assert r.status_code == 201, r.text
    check(c, [("POST", f"/appointments/{aid}/consultation", dh, 409, {"json": cons}), ("POST", f"/appointments/{aid}/consultation", dh, 422, {"json": {**cons, "follow_up_date": PAST}}),
              ("GET", f"/consultations/{r.json()['id']}", patient, 200), ("GET", "/consultations/999", patient, 404), ("GET", "/consultations/me", patient, 200),
              ("PATCH", f"/appointments/{aid}/cancel", patient, 409)])
    aid2 = book(c, patient, ids[2]).json()["id"]
    assert c.patch(f"/appointments/{aid2}/cancel", headers=patient).json()["status"] == "CANCELLED"
    check(c, [("PATCH", f"/appointments/{aid2}/cancel", patient, 409), ("POST", "/appointments", patient, 201, {"json": {"slot_id": ids[2]}}),
              ("GET", "/admin/reports/appointments", admin, 200), ("GET", "/admin/reports/appointments", patient, 403)])

def test_client_scripts_and_supervisor(monkeypatch):
    p = MagicMock(); p.wait.side_effect = supervisor.subprocess.TimeoutExpired("x", 1)
    supervisor.stop_services({"x": p}); p.kill.assert_called()
    assert asyncio.run(supervisor.start_services()) == {}  # every service is already up
    monkeypatch.setitem(svc.SERVICE_URLS, "auth", "http://127.0.0.1:1")
    with pytest.raises(ServiceUnavailableError):
        svc.call("auth", "GET", "/health")
    run = lambda *argv: (monkeypatch.setattr(sys, "argv", ["create_admin.py", *argv]), runpy.run_path("scripts/create_admin.py", run_name="__main__"))
    run("root@t.com", "Root12345", "Root")
    for argv in (("root@t.com", "Root12345", "Root"), ()):  # duplicate email, wrong arguments
        with pytest.raises(SystemExit):
            run(*argv)
