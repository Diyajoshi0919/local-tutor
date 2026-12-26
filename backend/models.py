"""Database tables."""
from datetime import date, datetime, timezone

from sqlmodel import Field, SQLModel


class Document(SQLModel, table=True):
    id: str = Field(primary_key=True)
    filename: str
    path: str
    chunks: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Chat(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)


class Message(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    chat_id: int = Field(index=True)
    mine: bool
    text: str
    sources: str = "[]"  # JSON text


class Syllabus(SQLModel, table=True):
    id: int = Field(default=1, primary_key=True)  # only one row
    data: str = "[]"  # JSON text


class Grade(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    topic: str
    score: int


class Card(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    q: str
    a: str
    due: date = Field(default_factory=date.today)
    ease: float = 2.5
    interval: int = 0
    reps: int = 0
