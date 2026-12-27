"""Database tables. New columns must also be added to NEW_COLUMNS in database.py."""
from datetime import date, datetime, timezone

from sqlmodel import Field, SQLModel


def now() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password: str  # salt and scrypt hash, never the password itself


class Login(SQLModel, table=True):
    token_hash: str = Field(primary_key=True)
    user_id: int
    expires: datetime


class Document(SQLModel, table=True):
    id: str = Field(primary_key=True)
    user_id: int | None = Field(default=None, index=True)
    filename: str
    path: str  # empty for pasted text and web pages
    sha: str = ""  # to notice the same file twice
    chunks: int = 0
    # new -> reading -> topics -> ready, or failed
    status: str = "reading"
    error: str = ""
    created_at: datetime = Field(default_factory=now)


class Topic(SQLModel, table=True):
    """One line of the syllabus. Every topic belongs to a document."""
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    doc_id: str = Field(index=True)
    name: str


class PracticeQuestion(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    topic_id: int = Field(index=True)
    question: str
    hint: str
    answer: str


class Chat(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int | None = Field(default=None, index=True)


class Message(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    chat_id: int = Field(index=True)
    mine: bool
    text: str
    sources: str = "[]"  # JSON text
    created_at: datetime | None = Field(default_factory=now)


class Grade(SQLModel, table=True):
    """One practice answer. It keeps its own text, so history survives deletions."""
    id: int | None = Field(default=None, primary_key=True)
    user_id: int | None = Field(default=None, index=True)
    topic_id: int | None = None
    question_id: int | None = None
    topic: str
    question: str = ""
    answer: str = ""
    feedback: str = ""
    score: int
    created_at: datetime | None = Field(default_factory=now)


class Card(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int | None = Field(default=None, index=True)
    topic_id: int | None = None
    q: str
    a: str
    due: date = Field(default_factory=date.today)
    ease: float = 2.5
    interval: int = 0
    reps: int = 0
