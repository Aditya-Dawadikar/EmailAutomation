import os
from email.message import EmailMessage
import smtplib
from typing import Optional

from dotenv import load_dotenv


load_dotenv()


def _get_env(var_name: str, default: Optional[str] = None) -> Optional[str]:
    return os.getenv(var_name, default)


def send_simple_email(to_email: str, subject: str, body: str) -> None:
    smtp_host = _get_env("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(_get_env("SMTP_PORT", "587"))
    sender_email = _get_env("SENDER_EMAIL")
    sender_password = _get_env("SENDER_PASSWORD")

    if not sender_email or not sender_password:
        raise RuntimeError("Missing SENDER_EMAIL or SENDER_PASSWORD in environment")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(smtp_host, smtp_port) as smtp:
        smtp.ehlo()
        if smtp_port in (587, 25):
            smtp.starttls()
            smtp.ehlo()
        smtp.login(sender_email, sender_password)
        smtp.send_message(msg)
