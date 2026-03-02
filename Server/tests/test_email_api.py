import sys
import pathlib
import pytest
from sqlmodel import SQLModel, create_engine, Session, Field
from typing import Optional

# Ensure Server root is importable
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def in_memory_db_with_template(monkeypatch):
    # create engine first
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})

    def get_session():
        return Session(engine)

    # import db module and attach a Template model dynamically before importing email_api
    import db

    # Define a minimal Template model so email_api can query it
    class Template(SQLModel, table=True):
        id: Optional[int] = Field(default=None, primary_key=True)
        name: str
        content: Optional[str] = None

    # attach to db module so `from db import Template` in email_api resolves
    setattr(db, "Template", Template)

    # override engine and get_session used by app
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "get_session", get_session)

    # create all tables (User, EmailSend, EmailLog, Template, etc.)
    SQLModel.metadata.create_all(engine)

    yield


def test_send_to_user_with_template(monkeypatch):
    # import email_api after template model exists
    from controllers import email_api
    import db

    # create a user and a template
    with db.get_session() as session:
        user = db.User(email="templater@example.com", first_name="T", last_name="User")
        session.add(user)
        tpl = db.Template(name="tpl1", content="hi {{first_name}}")
        session.add(tpl)
        session.commit()
        session.refresh(user)
        session.refresh(tpl)

    # prepare_email should be called and return subject/body/attachments
    prepared = {"subject": "SUBJ", "body": "BODY", "attachments": []}
    monkeypatch.setattr("controllers.email_api.prepare_email", lambda **kw: prepared)

    sent_calls = []

    def fake_send(to_email, subject, body, attachments=None):
        sent_calls.append((to_email, subject, body, attachments))

    monkeypatch.setattr("controllers.email_api.smtp_controller.send_simple_email", fake_send)

    res = email_api.send_to_user(user_id=user.id, template_id=tpl.id, template_vars={})

    assert res["status"] == "sent"
    assert res["user_id"] == user.id
    assert "send_id" in res
    assert len(sent_calls) == 1
    assert sent_calls[0][0] == "templater@example.com"


def test_send_to_user_missing_template_returns_404(monkeypatch):
    from controllers import email_api
    import db

    # create a user
    with db.get_session() as session:
        user = db.User(email="no_tpl@example.com")
        session.add(user)
        session.commit()
        session.refresh(user)

    # call with a non-existing template id
    with pytest.raises(Exception) as exc:
        email_api.send_to_user(user_id=user.id, template_id=9999)
    # FastAPI HTTPException is raised; check for 404 detail if available
    assert "Template not found" in str(exc.value)


def test_prepare_email_error_results_in_500(monkeypatch):
    from controllers import email_api
    import db

    with db.get_session() as session:
        user = db.User(email="err_tpl@example.com")
        session.add(user)
        tpl = db.Template(name="tpl_err")
        session.add(tpl)
        session.commit()
        session.refresh(user)
        session.refresh(tpl)

    def raise_err(**kw):
        raise RuntimeError("preprocessor failed")

    monkeypatch.setattr("controllers.email_api.prepare_email", raise_err)
    monkeypatch.setattr("controllers.email_api.smtp_controller.send_simple_email", lambda *a, **k: None)

    with pytest.raises(Exception) as exc:
        email_api.send_to_user(user_id=user.id, template_id=tpl.id)
    assert "preprocessor failed" in str(exc.value)
