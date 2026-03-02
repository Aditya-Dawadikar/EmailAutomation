from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from sqlmodel import select
from sqlalchemy.exc import IntegrityError
from typing import Optional, List, Dict
from datetime import date

from . import email_controller as smtp_controller
from aws_s3 import download_object
from db import get_session, User, EmailSend, EmailLog, Template
from email_preprocessor import prepare_email
import os

S3_BUCKET = os.getenv("S3_BUCKET")

router = APIRouter(tags=["email"])


class SendEmail(BaseModel):
    to_email: EmailStr
    subject: str = "Hello from Email Automation"
    body: str = "Hello! This is a test email."


class Receiver(BaseModel):
    to_email: EmailStr


@router.post("/users/{user_id}/send")
def send_to_user(user_id: int, template_id: Optional[int] = None, template_vars: dict = None):
    """Send a pregenerated template email to a user by user_id.

    `template_vars` may be used to fill template placeholders. If omitted,
    the user's `first_name` and `last_name` will be used.
    """
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Build template values
        vars = {
            "first_name": user.first_name or "",
            "last_name": user.last_name or "",
            "email": user.email,
        }
        if template_vars:
            vars.update(template_vars)

        subject = f"Hello {vars['first_name'] or vars['email']}"
        body = (
            f"Hi {vars['first_name'] or 'there'},\n\n"
            "This is an automated message from Email Automation.\n\n"
            "Best regards,\nEmail Automation Team"
        )

        attachments: List[str] = []

        # If a template_id is provided, use the preprocessor to prepare subject/body/attachments
        if template_id:
            tpl = session.get(Template, template_id)
            if not tpl:
                raise HTTPException(status_code=404, detail="Template not found")

            prepared = prepare_email(user=user, template=tpl, template_vars=template_vars, s3_bucket=S3_BUCKET)
            subject = prepared["subject"]
            body = prepared["body"]
            attachments = prepared["attachments"]

        try:
            smtp_controller.send_simple_email(to_email=user.email, subject=subject, body=body, attachments=attachments)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        # record send with subject/body
        send = EmailSend(user_id=user.id, subject=subject, body=body)
        session.add(send)
        session.commit()
        session.refresh(send)

        # also record lightweight log entry
        log = EmailLog(user_id=user.id, sent_at=send.sent_at)
        session.add(log)
        session.commit()
        session.refresh(log)

        # capture primitive values while session is active to avoid DetachedInstanceError
        out_user_id = user_id
        out_send_id = send.id
        out_sent_at = send.sent_at.isoformat()

    return {"status": "sent", "user_id": out_user_id, "send_id": out_send_id, "sent_at": out_sent_at}


@router.post("/send-email")
def send_email(payload: SendEmail):
    try:
        smtp_controller.send_simple_email(
            to_email=payload.to_email, subject=payload.subject, body=payload.body
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # record the send in DB as well (creates user if necessary)
    with get_session() as session:
        stmt = select(User).where(User.email == payload.to_email)
        user = session.exec(stmt).first()
        if not user:
            user = User(email=payload.to_email)
            session.add(user)
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                user = session.exec(stmt).first()
            else:
                session.refresh(user)

        send = EmailSend(user_id=user.id)
        session.add(send)
        session.commit()
        session.refresh(send)

        log = EmailLog(user_id=user.id, sent_at=send.sent_at)
        session.add(log)
        session.commit()
        session.refresh(log)

    return {"status": "sent", "to": payload.to_email}


@router.post("/submit-receiver")
def submit_receiver(payload: Receiver):
    with get_session() as session:
        stmt = select(User).where(User.email == payload.to_email)
        user = session.exec(stmt).first()
        if not user:
            user = User(email=payload.to_email)
            session.add(user)
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                user = session.exec(stmt).first()
            else:
                session.refresh(user)

        send = EmailSend(user_id=user.id)
        session.add(send)
        session.commit()
        session.refresh(send)

        log = EmailLog(user_id=user.id, sent_at=send.sent_at)
        session.add(log)
        session.commit()
        session.refresh(log)

    return {"status": "recorded", "user_id": user.id, "sent_at": send.sent_at.isoformat()}


@router.get("/logs")
def list_logs(limit: int = 100, offset: int = 0, user_id: Optional[int] = None):
    """List recent EmailLog entries. Optional filter by `user_id`."""
    with get_session() as session:
        stmt = select(EmailLog).order_by(EmailLog.sent_at.desc())
        if user_id:
            stmt = stmt.where(EmailLog.user_id == user_id)
        logs = session.exec(stmt.offset(offset).limit(limit)).all()
        return [
            {"id": l.id, "user_id": l.user_id, "sent_at": l.sent_at.isoformat()} for l in logs
        ]


@router.get("/users/{user_id}/logs")
def get_user_logs(user_id: int, limit: int = 100, offset: int = 0):
    """List logs for a specific user."""
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        stmt = select(EmailLog).where(EmailLog.user_id == user_id).order_by(EmailLog.sent_at.desc())
        logs = session.exec(stmt.offset(offset).limit(limit)).all()
        return [
            {"id": l.id, "sent_at": l.sent_at.isoformat()} for l in logs
        ]


@router.get("/users/{user_id}/logs/daily-counts")
def get_user_logs_daily(user_id: int, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, int]:
    """Return counts of sends per day for a user between optional date range."""
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        stmt = select(EmailLog).where(EmailLog.user_id == user_id)
        logs = session.exec(stmt).all()
        counts = {}
        for l in logs:
            d = l.sent_at.date().isoformat()
            if start_date and d < start_date.isoformat():
                continue
            if end_date and d > end_date.isoformat():
                continue
            counts[d] = counts.get(d, 0) + 1
        return counts
