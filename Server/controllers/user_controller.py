from fastapi import APIRouter, HTTPException
from typing import List, Optional
from pydantic import BaseModel, EmailStr
from datetime import datetime
from sqlmodel import select
from sqlalchemy.exc import IntegrityError

from db import get_session, User, EmailSend

router = APIRouter(prefix="/users", tags=["users"])


class UserCreate(BaseModel):
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class UserRead(BaseModel):
    id: int
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    created_at: datetime


class UserUpdate(BaseModel):
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None


@router.post("/", response_model=UserRead)
def create_user(payload: UserCreate):
    with get_session() as session:
        stmt = select(User).where(User.email == payload.email)
        existing = session.exec(stmt).first()
        if existing:
            raise HTTPException(status_code=400, detail="User already exists")
        user = User(email=payload.email, first_name=payload.first_name, last_name=payload.last_name)
        session.add(user)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            # Another request may have inserted the same email concurrently
            existing = session.exec(stmt).first()
            if existing:
                raise HTTPException(status_code=409, detail="User already exists")
            raise
        session.refresh(user)
        return user


@router.get("/", response_model=List[UserRead])
def list_users():
    with get_session() as session:
        stmt = select(User)
        users = session.exec(stmt).all()
        return users


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int):
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user


@router.put("/{user_id}", response_model=UserRead)
def update_user(user_id: int, payload: UserUpdate):
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        user.email = payload.email
        user.first_name = payload.first_name
        user.last_name = payload.last_name
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


@router.delete("/{user_id}")
def delete_user(user_id: int):
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        session.delete(user)
        session.commit()
        return {"status": "deleted"}


@router.get("/{user_id}/send-days")
def get_send_days(user_id: int):
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        stmt = select(EmailSend.sent_date).where(EmailSend.user_id == user_id).distinct()
        rows = session.exec(stmt).all()
        dates = [d.isoformat() for d in rows]
        return {"user_id": user_id, "send_days": dates}


@router.get("/{user_id}/sends")
def list_sends(user_id: int):
    with get_session() as session:
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        stmt = select(EmailSend).where(EmailSend.user_id == user_id).order_by(EmailSend.sent_at.desc())
        sends = session.exec(stmt).all()
        return [
            {"id": s.id, "sent_at": s.sent_at.isoformat(), "sent_date": s.sent_date.isoformat()}
            for s in sends
        ]
