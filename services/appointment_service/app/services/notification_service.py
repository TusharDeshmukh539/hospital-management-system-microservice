import logging

from shared.client import call
from shared.config import settings
from shared.mailer import send_mail

logger = logging.getLogger("notification")


def _details(a, extra: str) -> str:
    lines = [f"Appointment #{a.id}", f"Doctor: {a.doctor_name}", f"Patient: {a.patient_name}",
             f"Date: {a.slot_date}", f"Time: {a.start_time:%H:%M} - {a.end_time:%H:%M}", f"Status: {a.status}"]
    if a.reason:
        lines.append(f"Reason: {a.reason}")
    return "\n".join(lines + ([extra] if extra else []))


# mail both sides, never raises
def notify(appointment, event: str, extra: str = "") -> None:
    if not settings.SMTP_HOST:  # mail is off
        return
    try:
        patient = call("patient", "GET", f"/internal/patients/{appointment.patient_id}")
        doctor = call("doctor", "GET", f"/internal/doctors/{appointment.doctor_id}")
        doctor_email = call("auth", "GET", f"/internal/users/{doctor['user_id']}")["email"]
        subject = f"Appointment #{appointment.id}: {event}"
        send_mail(patient["email"], subject, f"Hello {patient['full_name']},\n\n{event}.\n\n{_details(appointment, extra)}")
        send_mail(doctor_email, subject, f"Hello {doctor['full_name']},\n\n{event}.\n\n{_details(appointment, extra)}")
    except Exception:
        logger.exception("Could not prepare mails for appointment %s", appointment.id)