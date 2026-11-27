import logging
import smtplib
import threading
from email.message import EmailMessage

from shared.config import settings

logger = logging.getLogger("mailer")


def _send(message: EmailMessage) -> None:
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_STARTTLS:
                server.starttls()
            if settings.SMTP_USERNAME:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(message)
    except Exception:  # a mail problem never breaks the request
        logger.exception("Could not send mail to %s", message["To"])


# send in background so the request is not slowed down
def send_mail(to: str, subject: str, body: str) -> None:
    if not settings.SMTP_HOST or not to:
        return
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM or settings.SMTP_USERNAME
    message["To"], message["Subject"] = to, subject
    message.set_content(body)
    threading.Thread(target=_send, args=(message,), daemon=True).start()
