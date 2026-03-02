from fastapi import APIRouter, HTTPException
from typing import List, Optional, Dict
from datetime import datetime
from pydantic import BaseModel

from sqlmodel import select

from db import get_session, Template, ResumeVersion
from aws_s3 import generate_presigned_get
import os

S3_BUCKET = os.getenv("S3_BUCKET")

router = APIRouter(prefix="/templates", tags=["templates"])


class TemplateCreate(BaseModel):
    name: str
    description: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    resume_version_id: Optional[int] = None


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    resume_version_id: Optional[int] = None


@router.post(
    "/",
    response_model=Template,
    description=(
        "Templates use Python's str.format placeholders. Available variables: {first_name}, "
        "{last_name}, {email}. Additional variables can be provided at send-time via "
        "`template_vars`. Use double braces `{{` and `}}` to include literal braces. Only "
        "simple `{key}` substitutions are supported (no control structures). The server "
        "automatically sets `created_at` and `updated_at` — do not provide them in the request."
    ),
)
def create_template(template: TemplateCreate):
    """Create a template.

    Templating rules are documented in the OpenAPI description for this endpoint.
    """
    now = datetime.utcnow()
    # validate resume_version_id if provided
    with get_session() as session:
        if template.resume_version_id is not None:
            rv = session.get(ResumeVersion, template.resume_version_id)
            if not rv:
                raise HTTPException(status_code=400, detail="resume_version_id not found")

        tpl = Template(
            name=template.name,
            description=template.description,
            subject=template.subject,
            body=template.body,
            resume_version_id=template.resume_version_id,
            created_at=now,
            updated_at=now,
        )
        # enforce that templates only refer to resume_version_id; never accept resume_path from client
        tpl.resume_path = None
        session.add(tpl)
        session.commit()
        session.refresh(tpl)
        return tpl


@router.get("/")
def list_templates(limit: int = 100, offset: int = 0):
    with get_session() as session:
        stmt = select(Template).offset(offset).limit(limit)
        templates = session.exec(stmt).all()
        results: List[Dict] = []
        for tpl in templates:
            data = tpl.dict()
            download_url = None
            resume_key = None
            # prefer resume_version_id; legacy resume_path is ignored for new templates but still supported for retrieval
            if tpl.resume_version_id:
                rv = session.get(ResumeVersion, tpl.resume_version_id)
                if rv and rv.path:
                    resume_key = rv.path
            elif tpl.resume_path:
                resume_key = tpl.resume_path

            if resume_key and S3_BUCKET:
                try:
                    download_url = generate_presigned_get(S3_BUCKET, resume_key)
                except Exception:
                    download_url = None

            data["download_url"] = download_url
            results.append(data)
        return results


@router.get("/{template_id}")
def get_template(template_id: int):
    with get_session() as session:
        tpl = session.get(Template, template_id)
        if not tpl:
            raise HTTPException(status_code=404, detail="Template not found")
        data = tpl.dict()
        download_url = None
        resume_key = None
        if tpl.resume_version_id:
            rv = session.get(ResumeVersion, tpl.resume_version_id)
            if rv and rv.path:
                resume_key = rv.path
        elif tpl.resume_path:
            resume_key = tpl.resume_path

        if resume_key and S3_BUCKET:
            try:
                download_url = generate_presigned_get(S3_BUCKET, resume_key)
            except Exception:
                download_url = None

        data["download_url"] = download_url
        return data


@router.put("/{template_id}", response_model=Template)
def update_template(template_id: int, incoming: TemplateUpdate):
    with get_session() as session:
        tpl = session.get(Template, template_id)
        if not tpl:
            raise HTTPException(status_code=404, detail="Template not found")
        # only apply provided fields
        if incoming.name is not None:
            tpl.name = incoming.name
        if incoming.description is not None:
            tpl.description = incoming.description
        if incoming.subject is not None:
            tpl.subject = incoming.subject
        if incoming.body is not None:
            tpl.body = incoming.body
        # enforce resume_version_id-only policy; validate id and clear any resume_path
        if incoming.resume_version_id is not None:
            rv = session.get(ResumeVersion, incoming.resume_version_id)
            if not rv:
                raise HTTPException(status_code=400, detail="resume_version_id not found")
            tpl.resume_version_id = incoming.resume_version_id
            tpl.resume_path = None
        tpl.updated_at = datetime.utcnow()
        session.add(tpl)
        session.commit()
        session.refresh(tpl)
        return tpl


@router.delete("/{template_id}")
def delete_template(template_id: int):
    with get_session() as session:
        tpl = session.get(Template, template_id)
        if not tpl:
            raise HTTPException(status_code=404, detail="Template not found")
        session.delete(tpl)
        session.commit()
        return {"status": "deleted"}
