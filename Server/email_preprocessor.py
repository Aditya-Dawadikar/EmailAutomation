import os
from typing import List, Optional, Dict


def _get_server_static_dir() -> str:
    # Server/static relative to this file
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "static"))


def prepare_email(user, template, template_vars: Optional[Dict] = None, s3_bucket: Optional[str] = None):
    """Prepare an email by rendering template with user data and ensuring resume attachment.

    Returns dict: { 'subject': str, 'body': str, 'attachments': [local_paths] }
    """
    vars = {
        "first_name": getattr(user, "first_name", "") or "",
        "last_name": getattr(user, "last_name", "") or "",
        "email": getattr(user, "email", ""),
    }
    if template_vars:
        vars.update(template_vars)

    # Render subject/body with simple format, fall back on raw values
    subject = template.subject or f"Hello {vars.get('first_name') or vars.get('email')}"
    body = template.body or (f"Hi {vars.get('first_name') or 'there'},\n\nThis is an automated message.\n")
    try:
        subject = subject.format(**vars)
    except Exception:
        pass
    try:
        body = body.format(**vars)
    except Exception:
        pass

    attachments: List[str] = []

    # resolve resume key from template: resume_version_id or resume_path
    resume_key = None
    if getattr(template, "resume_version_id", None):
        # fetch ResumeVersion lazily to avoid import cycles
        from db import get_session, ResumeVersion

        with get_session() as session:
            rv = session.get(ResumeVersion, template.resume_version_id)
            if rv and rv.path:
                resume_key = rv.path
    elif getattr(template, "resume_path", None):
        resume_key = template.resume_path

    if resume_key:
        # local path under static/resumes
        server_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ""))
        local_dir = os.path.join(_get_server_static_dir(), "resumes")
        os.makedirs(local_dir, exist_ok=True)
        filename = f"{os.path.basename(resume_key)}"
        local_path = os.path.join(local_dir, filename)

        if os.path.isfile(local_path):
            attachments.append(local_path)
        else:
            # try to download from S3 if configured
            if s3_bucket:
                from aws_s3 import download_object

                try:
                    download_object(s3_bucket, resume_key, local_path)
                    attachments.append(local_path)
                except Exception:
                    # if download fails, skip attachment
                    pass
            else:
                # no S3 bucket configured and file not local; skip
                pass

    return {"subject": subject, "body": body, "attachments": attachments}
