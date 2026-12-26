"""Local AI Tutor API. Run from the repo root:  uvicorn backend.main:app --reload"""
import json
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlmodel import Session, select

from backend import ai__client, study, web
from backend.database import UPLOAD_DIR, create_tables, get_session
from backend.models import Card, Chat, Document, Message

MAX_BYTES = 20 * 1024 * 1024  # 20 MB
log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(title="Local AI Tutor", lifespan=lifespan)
app.include_router(study.router)

# Let the website (Vite) call this server.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
def bad_request(request: Request, error: RequestValidationError):
    """Keep every error in the shape {"detail": "message"}."""
    first = error.errors()[0]
    field = ".".join(str(part) for part in first["loc"][1:])
    return JSONResponse({"detail": f"{field}: {first['msg']}"}, status_code=422)


class UploadResult(BaseModel):
    doc_id: str
    filename: str
    chunks: int


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str


class Import(BaseModel):
    type: Literal["text", "url"]
    content: str


class Question(BaseModel):
    question: str
    style: Literal["simple", "hints", "exam"] = "simple"
    chat_id: int | None = None


class Source(BaseModel):
    file: str
    page: int
    text: str


class Answer(BaseModel):
    answer: str
    sources: list[Source]


class MessageOut(BaseModel):
    mine: bool
    text: str
    sources: list[Source]


class ChatOut(BaseModel):
    id: int
    messages: list[MessageOut]


def add_cards(text: str, session: Session) -> None:
    """Make flashcards if the AI side can. A failure must not fail the upload."""
    if not ai__client.make_cards:
        return
    try:
        for card in ai__client.make_cards(text):
            session.add(Card(q=card["q"], a=card["a"]))
    except Exception:
        log.exception("make_cards failed")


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
    if ai__client.make_cards:
        from pypdf import PdfReader
        add_cards("\n".join(p.extract_text() or "" for p in PdfReader(path).pages), session)
    session.commit()
    return UploadResult(doc_id=doc_id, filename=filename, chunks=chunks)


@app.post("/import")
def import_notes(body: Import, session: Session = Depends(get_session)):
    content = body.content.strip()
    if not content:
        raise HTTPException(400, "Nothing to import")
    if len(content) > 200_000:
        raise HTTPException(413, "Text is too long")

    filename, text = "Pasted text", content
    if body.type == "url":
        try:
            filename, text = web.read_page(content)
        except ValueError as error:
            raise HTTPException(400, str(error))
        except OSError:
            raise HTTPException(400, "Could not open that link")
    if not text.strip():
        raise HTTPException(422, "No text found")

    doc_id = uuid.uuid4().hex[:12]
    try:
        chunks = ai__client.ingest_text(text, doc_id)
    except Exception:
        log.exception("ingest_text failed")
        raise HTTPException(500, "Could not save these notes. Is Ollama running?")

    session.add(Document(id=doc_id, filename=filename, path="", chunks=chunks))
    add_cards(text, session)
    session.commit()
    return {"filename": filename}


@app.post("/ask", response_model=Answer)
def ask_route(body: Question, session: Session = Depends(get_session)):
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "Question is empty")
    if body.chat_id is not None and not session.get(Chat, body.chat_id):
        raise HTTPException(404, "Chat not found")
    try:
        result = ai__client.ask(question, style=body.style)
    except Exception:
        log.exception("ask failed")
        raise HTTPException(500, "Could not get an answer. Is Ollama running?")

    names = {d.id: d.filename for d in session.exec(select(Document)).all()}
    sources = [
        Source(file=names.get(s.get("doc_id"), "Your notes"), page=s["page"], text=s["text"])
        for s in result["sources"]
    ]

    if body.chat_id is not None:
        session.add(Message(chat_id=body.chat_id, mine=True, text=question))
        session.add(Message(chat_id=body.chat_id, mine=False, text=result["answer"],
                            sources=json.dumps([s.model_dump() for s in sources])))
        session.commit()
    return Answer(answer=result["answer"], sources=sources)


@app.get("/chats", response_model=list[ChatOut])
def chats(session: Session = Depends(get_session)):
    result = []
    for chat in session.exec(select(Chat).order_by(Chat.id)).all():
        rows = session.exec(
            select(Message).where(Message.chat_id == chat.id).order_by(Message.id)
        ).all()
        result.append(ChatOut(id=chat.id, messages=[
            MessageOut(mine=m.mine, text=m.text, sources=json.loads(m.sources)) for m in rows
        ]))
    return result


@app.post("/chats", response_model=ChatOut)
def new_chat(session: Session = Depends(get_session)):
    chat = Chat()
    session.add(chat)
    session.commit()
    session.refresh(chat)
    return ChatOut(id=chat.id, messages=[])


@app.delete("/chats/{chat_id}/messages", response_model=ChatOut)
def clear_chat(chat_id: int, session: Session = Depends(get_session)):
    if not session.get(Chat, chat_id):
        raise HTTPException(404, "Chat not found")
    for message in session.exec(select(Message).where(Message.chat_id == chat_id)).all():
        session.delete(message)
    session.commit()
    return ChatOut(id=chat_id, messages=[])


@app.get("/documents", response_model=list[DocumentInfo])
def documents(session: Session = Depends(get_session)):
    rows = session.exec(select(Document).order_by(Document.created_at)).all()
    return [DocumentInfo(doc_id=d.id, filename=d.filename) for d in rows]
