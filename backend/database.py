"""Database connection."""
import os
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

from backend import models  # noqa: F401  (registers the table before create_tables)

# Everything is stored inside backend/ (tests override this with TUTOR_DATA_DIR).
DATA_DIR = Path(os.getenv("TUTOR_DATA_DIR", Path(__file__).parent))
UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DATA_DIR / 'tutor.db'}",
    connect_args={"check_same_thread": False},  # FastAPI uses several threads
)


def create_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
