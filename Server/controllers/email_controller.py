import os
import mimetypes
from email.message import EmailMessage
from email.utils import make_msgid
import smtplib
from typing import Optional, List

from dotenv import load_dotenv


load_dotenv()


def _get_env(var_name: str, default: Optional[str] = None) -> Optional[str]:
    return os.getenv(var_name, default)


def send_simple_email(to_email: str, subject: str, body: str, attachments: Optional[List[str]] = None) -> None:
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

    # Attach files if provided
    if attachments:
        for file_path in attachments:
            if not os.path.isfile(file_path):
                continue
            ctype, encoding = mimetypes.guess_type(file_path)
            if ctype is None:
                maintype, subtype = ("application", "octet-stream")
            else:
                maintype, subtype = ctype.split("/", 1)
            with open(file_path, "rb") as f:
                data = f.read()
            msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=os.path.basename(file_path))

    with smtplib.SMTP(smtp_host, smtp_port) as smtp:
        smtp.ehlo()
        if smtp_port in (587, 25):
            smtp.starttls()
            smtp.ehlo()
        smtp.login(sender_email, sender_password)
        smtp.send_message(msg)
