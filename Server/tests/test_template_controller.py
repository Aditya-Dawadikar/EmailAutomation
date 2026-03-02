import sys
import pathlib
import importlib
import os
import pytest
from sqlmodel import SQLModel, create_engine, Session, Field
from typing import Optional
from datetime import datetime

# Ensure Server root is importable
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def in_memory_db_for_templates(monkeypatch):
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})

    def get_session():
        return Session(engine)

    import db

    # Define minimal Template and ResumeVersion models expected by the controller
    # but only define/inject them if they aren't already present to avoid
    # duplicate table/class registration across tests.
    if not hasattr(db, "Template"):
        class Template(SQLModel, table=True):
            id: Optional[int] = Field(default=None, primary_key=True)
            name: str
            description: Optional[str] = None
            subject: Optional[str] = None
            body: Optional[str] = None
            resume_version_id: Optional[int] = None
            resume_path: Optional[str] = None
            created_at: Optional[datetime] = None
            updated_at: Optional[datetime] = None

        setattr(db, "Template", Template)

    if not hasattr(db, "ResumeVersion"):
        class ResumeVersion(SQLModel, table=True):
            id: Optional[int] = Field(default=None, primary_key=True)
            path: Optional[str] = None

        setattr(db, "ResumeVersion", ResumeVersion)

    # Patch db engine and get_session used by the app
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "get_session", get_session)

    # Reload controller so it picks up the injected models
    import controllers.template_controller as tplc
    importlib.reload(tplc)

    # Create tables
    SQLModel.metadata.create_all(engine)

    yield


def test_create_template_with_resume_version(monkeypatch):
    import db
    from controllers import template_controller as tplc

    # create a resume version
    with db.get_session() as session:
        rv = db.ResumeVersion(path="resumes/key.pdf")
        session.add(rv)
        session.commit()
        session.refresh(rv)

    tpl_in = tplc.TemplateCreate(name="T1", subject="S", body="B", resume_version_id=rv.id)
    tpl = tplc.create_template(tpl_in)

    assert tpl.name == "T1"
    assert tpl.resume_version_id == rv.id
    assert tpl.resume_path is None


def test_create_template_with_missing_resume_version_raises():
    from controllers import template_controller as tplc

    tpl_in = tplc.TemplateCreate(name="T2", resume_version_id=9999)
    with pytest.raises(Exception) as exc:
        tplc.create_template(tpl_in)
    assert "resume_version_id not found" in str(exc.value)


def test_list_and_get_template_with_presigned(monkeypatch):
    import db
    from controllers import template_controller as tplc

    # create resume version via session
    with db.get_session() as session:
        rv = db.ResumeVersion(path="resumes/abc.pdf")
        session.add(rv)
        session.commit()
        session.refresh(rv)

    # create template via controller to ensure required fields are set
    tpl_in = tplc.TemplateCreate(name="Tlist", subject="S", body="B", resume_version_id=rv.id)
    tpl = tplc.create_template(tpl_in)

    # mock presigned URL generator and ensure S3_BUCKET is set before reloading controller
    monkeypatch.setenv("S3_BUCKET", "mybucket")
    importlib.reload(tplc)
    monkeypatch.setattr("controllers.template_controller.generate_presigned_get", lambda bucket, key: f"https://signed/{key}")

    lst = tplc.list_templates()
    assert isinstance(lst, list)
    assert any(t["name"] == "Tlist" for t in lst)

    got = tplc.get_template(tpl.id)
    assert got["name"] == "Tlist"
    assert got["download_url"] == "https://signed/resumes/abc.pdf"


def test_update_template_clears_resume_path_and_validates_resume(monkeypatch):
    import db
    from controllers import template_controller as tplc

    # create a template via controller, then set legacy resume_path directly
    tpl_in = tplc.TemplateCreate(name="Legacy", subject="S", body="B")
    tpl = tplc.create_template(tpl_in)

    with db.get_session() as session:
        tpl_row = session.get(db.Template, tpl.id)
        tpl_row.resume_path = "old/path.pdf"
        session.add(tpl_row)
        session.commit()
        session.refresh(tpl_row)

    # create a resume version to point to
    with db.get_session() as session:
        rv = db.ResumeVersion(path="new/path.pdf")
        session.add(rv)
        session.commit()
        session.refresh(rv)

    incoming = tplc.TemplateUpdate(name="LegacyUpdated", resume_version_id=rv.id)
    updated = tplc.update_template(tpl.id, incoming)
    assert updated.name == "LegacyUpdated"
    assert updated.resume_version_id == rv.id
    assert updated.resume_path is None


def test_delete_template():
    import db
    from controllers import template_controller as tplc
    # create via controller
    tpl_in = tplc.TemplateCreate(name="ToDelete", subject="S", body="B")
    tpl = tplc.create_template(tpl_in)

    resp = tplc.delete_template(tpl.id)
    assert resp == {"status": "deleted"}

    with pytest.raises(Exception) as exc:
        tplc.get_template(tpl.id)
    assert "Template not found" in str(exc.value)
