"""Local AI Tutor API. Run from the repo root:  uvicorn backend.main:app --reload"""
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlmodel import Session, select

from backend import ai__client
from backend.database import UPLOAD_DIR, create_tables, get_session
from backend.models import Document

MAX_BYTES = 20 * 1024 * 1024  # 20 MB
log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(title="Local AI Tutor", lifespan=lifespan)

# Let Member C's website (Vite) call this server.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Shapes from the shared contract (don't change without telling the team) ----------
class UploadResult(BaseModel):
    doc_id: str
    filename: str
    chunks: int


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str


class Question(BaseModel):
    question: str


class Source(BaseModel):
    page: int
    text: str


class Answer(BaseModel):
    answer: str
    sources: list[Source]


# ---------- Routes ----------
# Plain "def" (not "async def"): the AI calls are slow, and FastAPI runs
# plain functions in a thread so the server doesn't freeze.
@app.post("/upload", response_model=UploadResult)
def upload(file: UploadFile = File(...), session: Session = Depends(get_session)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 20 MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "Please upload a PDF file")

    doc_id = uuid.uuid4().hex[:12]
    filename = Path(file.filename or "document.pdf").name
    path = UPLOAD_DIR / f"{doc_id}.pdf"  # never use the user's name as a path
    path.write_bytes(data)

    try:
        chunks = ai__client.ingest_pdf(str(path), doc_id)
    except Exception:
        log.exception("ingest_pdf failed")
        path.unlink(missing_ok=True)
        raise HTTPException(500, "Could not read this PDF. Is Ollama running?")
    if chunks == 0:
        path.unlink(missing_ok=True)
        raise HTTPException(422, "No text found in this PDF (is it a scanned image?)")

    session.add(Document(id=doc_id, filename=filename, path=str(path), chunks=chunks))
    session.commit()
    return UploadResult(doc_id=doc_id, filename=filename, chunks=chunks)


@app.post("/ask", response_model=Answer)
def ask_route(body: Question):
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "Question is empty")
    try:
        return ai__client.ask(question)
    except Exception:
        log.exception("ask failed")
        raise HTTPException(500, "Could not get an answer. Is Ollama running?")


@app.get("/documents", response_model=list[DocumentInfo])
def documents(session: Session = Depends(get_session)):
    rows = session.exec(select(Document).order_by(Document.created_at)).all()
    return [DocumentInfo(doc_id=d.id, filename=d.filename) for d in rows]
