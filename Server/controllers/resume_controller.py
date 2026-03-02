from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import List, Dict, Optional
from datetime import datetime

from sqlmodel import select

from db import get_session, ResumeVersion
import os
from aws_s3 import generate_presigned_put, upload_fileobj, generate_presigned_get

S3_BUCKET = os.getenv("S3_BUCKET")

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/", response_model=ResumeVersion)
def create_resume(resume: ResumeVersion):
    resume.created_at = resume.created_at or datetime.utcnow()
    with get_session() as session:
        session.add(resume)
        session.commit()
        session.refresh(resume)
        return resume


@router.post("/presign")
def presign_upload(payload: Dict[str, str]):
    """Request a presigned upload URL.

    Payload: { "file_name": "resume.pdf", "resume_id": <optional> }
    Returns: { "upload_url": ..., "s3_key": ..., "resume_id": ... }
    """
    file_name = payload.get("file_name")
    if not file_name:
        raise HTTPException(status_code=400, detail="file_name required")

    resume_id = payload.get("resume_id")
    with get_session() as session:
        if resume_id:
            rv = session.get(ResumeVersion, int(resume_id))
            if not rv:
                raise HTTPException(status_code=404, detail="Resume id not found")
        else:
            rv = ResumeVersion(path="")
            session.add(rv)
            session.commit()
            session.refresh(rv)

        # Create s3 key and save to resume record
        s3_key = f"resumes/{rv.id}/{file_name}"
        rv.path = s3_key
        session.add(rv)
        session.commit()
        session.refresh(rv)

    if not S3_BUCKET:
        raise HTTPException(status_code=500, detail="S3_BUCKET not configured in environment")

    try:
        upload_url = generate_presigned_put(S3_BUCKET, s3_key)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"upload_url": upload_url, "s3_key": s3_key, "resume_id": rv.id}


@router.post("/upload")
def upload_and_create(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    version_name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
):
    """Accept a multipart form upload, upload file to S3, and create ResumeVersion record.

    Returns the created `ResumeVersion`.
    """
    if not S3_BUCKET:
        raise HTTPException(status_code=500, detail="S3_BUCKET not configured in environment")

    filename = os.path.basename(file.filename or "upload")

    # create DB row first to get an id
    rv = ResumeVersion(path="", version_name=version_name, name=name, description=description)
    with get_session() as session:
        session.add(rv)
        session.commit()
        session.refresh(rv)

        s3_key = f"resumes/{rv.id}/{filename}"

        # upload fileobj to s3
        try:
            upload_fileobj(S3_BUCKET, s3_key, file.file)
        except Exception as e:
            # cleanup created DB row on failure
            session.delete(rv)
            session.commit()
            raise HTTPException(status_code=500, detail=str(e))

        # update record with path
        rv.path = s3_key
        session.add(rv)
        session.commit()
        session.refresh(rv)

    return rv


@router.get("/", response_model=List[ResumeVersion])
def list_resumes(limit: int = 100, offset: int = 0):
    with get_session() as session:
        stmt = select(ResumeVersion).offset(offset).limit(limit)
        items = session.exec(stmt).all()
        results = []
        for rv in items:
            data = rv.dict()
            download_url = None
            if rv.path and S3_BUCKET:
                try:
                    download_url = generate_presigned_get(S3_BUCKET, rv.path)
                except Exception:
                    download_url = None
            data["download_url"] = download_url
            results.append(data)
        return results


@router.get("/{resume_id}")
def get_resume(resume_id: int):
    with get_session() as session:
        item = session.get(ResumeVersion, resume_id)
        if not item:
            raise HTTPException(status_code=404, detail="Resume not found")
        data = item.dict()
        download_url = None
        if item.path and S3_BUCKET:
            try:
                download_url = generate_presigned_get(S3_BUCKET, item.path)
            except Exception:
                download_url = None
        data["download_url"] = download_url
        return data


@router.put("/{resume_id}", response_model=ResumeVersion)
def update_resume(resume_id: int, incoming: ResumeVersion):
    with get_session() as session:
        item = session.get(ResumeVersion, resume_id)
        if not item:
            raise HTTPException(status_code=404, detail="Resume not found")
        item.path = incoming.path
        item.version_name = incoming.version_name
        item.name = incoming.name
        item.description = incoming.description
        session.add(item)
        session.commit()
        session.refresh(item)
        return item


@router.delete("/{resume_id}")
def delete_resume(resume_id: int):
    with get_session() as session:
        item = session.get(ResumeVersion, resume_id)
        if not item:
            raise HTTPException(status_code=404, detail="Resume not found")
        session.delete(item)
        session.commit()
        return {"status": "deleted"}
