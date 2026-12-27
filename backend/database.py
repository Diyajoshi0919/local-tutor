"""Database connection."""
import os
from pathlib import Path

from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

from backend import models  # noqa: F401  (registers the tables before create_tables)

# Everything is stored inside backend/ (tests override this with TUTOR_DATA_DIR).
DATA_DIR = Path(os.getenv("TUTOR_DATA_DIR", Path(__file__).parent))
UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DATA_DIR / 'tutor.db'}",
    connect_args={"check_same_thread": False, "timeout": 30},  # FastAPI uses several threads
)

# Columns added after the first version. create_all() makes new tables but does not
# change old ones, so an older tutor.db gets them here and keeps its data.
NEW_COLUMNS = {
    "document": {"user_id": "INTEGER", "sha": "VARCHAR NOT NULL DEFAULT ''",
                 "status": "VARCHAR NOT NULL DEFAULT 'topics'", "error": "VARCHAR NOT NULL DEFAULT ''"},
    "chat": {"user_id": "INTEGER"},
    "message": {"created_at": "DATETIME"},
    "grade": {"user_id": "INTEGER", "topic_id": "INTEGER", "question_id": "INTEGER",
              "question": "VARCHAR NOT NULL DEFAULT ''", "answer": "VARCHAR NOT NULL DEFAULT ''",
              "feedback": "VARCHAR NOT NULL DEFAULT ''", "created_at": "DATETIME"},
    "card": {"user_id": "INTEGER", "topic_id": "INTEGER"},
}


def create_tables() -> None:
    SQLModel.metadata.create_all(engine)
    with engine.begin() as db:
        for table, columns in NEW_COLUMNS.items():
            existing = {row[1] for row in db.execute(text(f"PRAGMA table_info({table})"))}
            for name, kind in columns.items():
                if name not in existing:
                    db.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {kind}"))
        # The server stopped in the middle of an upload: read the document now
        db.execute(text("UPDATE document SET status = 'reading' WHERE status = 'new'"))
        # Remove questions and cards whose topic no longer exists
        for table in ("practicequestion", "card"):
            db.execute(text(f"DELETE FROM {table} WHERE topic_id NOT IN (SELECT id FROM topic)"))


def get_session():
    with Session(engine) as session:
        yield session
