"""Database tables."""
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class Document(SQLModel, table=True):
    id: str = Field(primary_key=True)
    filename: str
    path: str
    chunks: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
