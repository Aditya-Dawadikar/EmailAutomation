from datetime import datetime, date
from typing import Optional, List

from sqlmodel import SQLModel, Field, create_engine, Session


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, nullable=False, unique=True)
    first_name: Optional[str] = Field(default=None, index=False)
    last_name: Optional[str] = Field(default=None, index=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EmailSend(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    sent_at: datetime = Field(default_factory=datetime.utcnow)
    sent_date: date = Field(default_factory=lambda: datetime.utcnow().date())
    subject: Optional[str] = Field(default=None)
    body: Optional[str] = Field(default=None)


class EmailLog(SQLModel, table=True):
    """A lightweight log of send instances for auditing and quick lookups."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    sent_at: datetime = Field(default_factory=datetime.utcnow)


class Template(SQLModel, table=True):
    """Pre-generated email templates."""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: Optional[str] = Field(default=None)
    subject: str = Field(nullable=False)
    description: Optional[str] = Field(default=None)
    body: Optional[str] = Field(default=None)
    resume_path: Optional[str] = Field(default=None)
    resume_version_id: Optional[int] = Field(default=None, foreign_key="resumeversion.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ResumeVersion(SQLModel, table=True):
    """Stores resume file versions which can be linked from templates."""
    id: Optional[int] = Field(default=None, primary_key=True)
    path: str = Field(nullable=False)
    version_name: Optional[str] = Field(default=None)
    name: Optional[str] = Field(default=None)
    description: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)



DATABASE_URL = "sqlite:///./email_automation.db"
engine = create_engine(
    DATABASE_URL, echo=False, connect_args={"check_same_thread": False}
)


def _table_columns(table_name: str) -> List[str]:
    """Return existing column names for a SQLite table."""
    with engine.connect() as conn:
        res = conn.exec_driver_sql(f"PRAGMA table_info('{table_name}')")
        return [row[1] for row in res.fetchall()]


def _ensure_column(table_name: str, column_sql: str) -> None:
    """Add column to table if it doesn't exist. `column_sql` is like 'first_name TEXT'."""
    cols = _table_columns(table_name)
    col_name = column_sql.split()[0]
    if col_name not in cols:
        with engine.connect() as conn:
            conn.exec_driver_sql(f"ALTER TABLE {table_name} ADD COLUMN {column_sql}")


def init_db() -> None:
    # create tables if missing
    SQLModel.metadata.create_all(engine)
    # ensure added columns exist for migrations
    # User: first_name, last_name
    _ensure_column("user", "first_name TEXT")
    _ensure_column("user", "last_name TEXT")
    # EmailSend: subject, body
    _ensure_column("emailsend", "subject TEXT")
    _ensure_column("emailsend", "body TEXT")
    # Template: resume_version_id
    _ensure_column("template", "resume_version_id INTEGER")
    # Template: name, description
    _ensure_column("template", "name TEXT")
    _ensure_column("template", "description TEXT")
    # ResumeVersion: name, description
    _ensure_column("resumeversion", "name TEXT")
    _ensure_column("resumeversion", "description TEXT")
    # Template table will be created by SQLModel.metadata.create_all


def get_session() -> Session:
    return Session(engine)
