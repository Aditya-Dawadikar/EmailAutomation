import sys
import pathlib
import pytest
from sqlmodel import SQLModel, create_engine, Session

from fastapi import HTTPException

# Ensure the Server package root is importable when tests run from Server/tests
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def in_memory_db(monkeypatch):
    # Create an in-memory SQLite DB and override get_session in app modules
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})

    def get_session():
        return Session(engine)

    # import app modules AFTER creating the engine so their models register
    import db
    import controllers.user_controller as user_controller

    # override db engine/session used by the app
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "get_session", get_session)
    monkeypatch.setattr(user_controller, "get_session", get_session)

    # now create tables for models defined in db
    SQLModel.metadata.create_all(engine)

    yield


def test_create_user_success():
    from controllers import user_controller

    payload = user_controller.UserCreate(
        email="alice@example.com", first_name="Alice", last_name="Wonder"
    )
    user = user_controller.create_user(payload)

    assert user.email == "alice@example.com"
    assert user.first_name == "Alice"
    assert user.last_name == "Wonder"
    assert getattr(user, "id") is not None


def test_create_user_duplicate_raises():
    from controllers import user_controller
    payload = user_controller.UserCreate(
        email="bob@example.com", first_name="Bob", last_name="Builder"
    )
    first = user_controller.create_user(payload)
    assert first.email == "bob@example.com"
    assert first.first_name == "Bob"

    with pytest.raises(HTTPException) as exc:
        user_controller.create_user(payload)
    assert exc.value.status_code == 400


def test_list_and_get_user():
    from controllers import user_controller
    import db

    # seed two users
    with db.get_session() as session:
        u1 = db.User(email="u1@example.com", first_name="Uone", last_name="Tester")
        u2 = db.User(email="u2@example.com", first_name="Utwo", last_name="Tester")
        session.add(u1)
        session.add(u2)
        session.commit()
        session.refresh(u1)
        session.refresh(u2)

    users = user_controller.list_users()
    assert any(u.email == "u1@example.com" for u in users)
    assert any(u.email == "u2@example.com" for u in users)

    # get specific user
    got = user_controller.get_user(u1.id)
    assert got.email == "u1@example.com"
    assert got.first_name == "Uone"


def test_update_user_and_delete():
    from controllers import user_controller
    import db

    with db.get_session() as session:
        u = db.User(email="change_me@example.com", first_name="Old", last_name="Name")
        session.add(u)
        session.commit()
        session.refresh(u)

    # update
    payload = user_controller.UserUpdate(
        email="changed@example.com", first_name="New", last_name="Name"
    )
    updated = user_controller.update_user(u.id, payload)
    assert updated.email == "changed@example.com"
    assert updated.first_name == "New"
    assert updated.last_name == "Name"

    # delete
    resp = user_controller.delete_user(u.id)
    assert resp == {"status": "deleted"}

    # now fetching should 404
    with pytest.raises(HTTPException) as exc:
        user_controller.get_user(u.id)
    assert exc.value.status_code == 404
