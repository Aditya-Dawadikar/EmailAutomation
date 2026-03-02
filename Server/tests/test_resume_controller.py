import sys
import pathlib
import importlib
import io
import pytest
from sqlmodel import SQLModel, create_engine, Session, Field
from typing import Optional
from datetime import datetime

# Ensure Server root is importable
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def in_memory_db_for_resumes(monkeypatch):
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})

    def get_session():
        return Session(engine)

    import db

    # Ensure ResumeVersion model exists on db module
    if not hasattr(db, "ResumeVersion"):
        class ResumeVersion(SQLModel, table=True):
            id: Optional[int] = Field(default=None, primary_key=True)
            path: Optional[str] = None
            version_name: Optional[str] = None
            name: Optional[str] = None
            description: Optional[str] = None
            created_at: Optional[datetime] = None

        setattr(db, "ResumeVersion", ResumeVersion)

    # Patch engine/get_session
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "get_session", get_session)

    # create tables
    SQLModel.metadata.create_all(engine)

    yield


def _reload_controller_with_env(monkeypatch, env=None):
    # set env vars before importing/reloading controller so module-level S3_BUCKET is populated
    if env:
        for k, v in env.items():
            monkeypatch.setenv(k, v)
    import controllers.resume_controller as rc
    importlib.reload(rc)
    return rc


def test_presign_upload_creates_resume_and_returns_url(monkeypatch):
    monkeypatch.setenv("S3_BUCKET", "mybucket")
    rc = _reload_controller_with_env(monkeypatch, env={"S3_BUCKET": "mybucket"})

    # mock presign
    monkeypatch.setattr("controllers.resume_controller.generate_presigned_put", lambda b, k: f"https://put/{k}")

    res = rc.presign_upload({"file_name": "resume.pdf"})

    assert "upload_url" in res and res["upload_url"].startswith("https://put/")
    assert res["s3_key"].endswith("resume.pdf")
    assert isinstance(res["resume_id"], int)


def test_presign_with_resume_id_not_found_raises(monkeypatch):
    monkeypatch.setenv("S3_BUCKET", "mybucket")
    rc = _reload_controller_with_env(monkeypatch, env={"S3_BUCKET": "mybucket"})

    with pytest.raises(Exception) as exc:
        rc.presign_upload({"file_name": "f.pdf", "resume_id": 9999})
    assert "Resume id not found" in str(exc.value)


def test_upload_and_create_success(monkeypatch):
    monkeypatch.setenv("S3_BUCKET", "mybucket")
    rc = _reload_controller_with_env(monkeypatch, env={"S3_BUCKET": "mybucket"})

    uploaded = []

    def fake_upload(bucket, key, fileobj):
        # read to simulate upload
        _ = fileobj.read()
        uploaded.append((bucket, key))

    monkeypatch.setattr("controllers.resume_controller.upload_fileobj", fake_upload)

    class DummyUpload:
        def __init__(self, filename, data=b"ok"):
            self.filename = filename
            self.file = io.BytesIO(data)

    rv = rc.upload_and_create(file=DummyUpload("mycv.pdf"), name="N", version_name="V", description="D")

    assert rv.path.endswith("mycv.pdf")
    assert uploaded, "upload_fileobj was not called"


def test_list_and_get_resume_with_presigned(monkeypatch):
    # create a resume record via controller
    import db
    # create controller without S3 first
    rc = _reload_controller_with_env(monkeypatch, env={"S3_BUCKET": "mybucket"})

    rv = db.ResumeVersion(path="resumes/1/file.pdf", name="n")
    with db.get_session() as session:
        session.add(rv)
        session.commit()
        session.refresh(rv)

    # mock presigned get and reload controller so it picks up S3_BUCKET
    monkeypatch.setenv("S3_BUCKET", "mybucket")
    rc = _reload_controller_with_env(monkeypatch, env={"S3_BUCKET": "mybucket"})
    monkeypatch.setattr("controllers.resume_controller.generate_presigned_get", lambda b, k: f"https://get/{k}")

    lst = rc.list_resumes()
    assert any(item["path"] == "resumes/1/file.pdf" for item in lst)

    got = rc.get_resume(rv.id)
    assert got["download_url"] == f"https://get/{rv.path}"


def test_update_and_delete_resume(monkeypatch):
    import db
    rc = _reload_controller_with_env(monkeypatch)

    # create resume via controller.create_resume
    rv_row = db.ResumeVersion(path="", name="x")
    with db.get_session() as session:
        session.add(rv_row)
        session.commit()
        session.refresh(rv_row)

    # update
    incoming = db.ResumeVersion(path="resumes/x.pdf", name="xx")
    updated = rc.update_resume(rv_row.id, incoming)
    assert updated.path == "resumes/x.pdf"

    # delete
    resp = rc.delete_resume(rv_row.id)
    assert resp == {"status": "deleted"}

    with pytest.raises(Exception):
        rc.get_resume(rv_row.id)
