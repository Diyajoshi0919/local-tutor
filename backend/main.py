"""Local AI Tutor API. Run from the repo root:  uvicorn backend.main:app --reload"""
import hashlib
import json
import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from sqlmodel import Session, delete, select

from backend import ai__client, auth, study, web, worker
from backend.auth import current_user
from backend.database import UPLOAD_DIR, create_tables, engine, get_session
from backend.models import Chat, Document, Grade, Message, PracticeQuestion, Topic, User

MAX_BYTES = 20 * 1024 * 1024  # 20 MB
log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    if os.getenv("TUTOR_NO_WORKER") != "1":  # tests run the worker themselves
        worker.start()
    yield


# The website reaches this server through its own address (see frontend/vite.config.js),
# so other websites get no access (no CORS) and the login cookie just works.
app = FastAPI(title="Local AI Tutor", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(study.router)


@app.exception_handler(RequestValidationError)
def bad_request(request: Request, error: RequestValidationError):
    """Keep every error in the shape {"detail": "message"}."""
    first = error.errors()[0]
    field = ".".join(str(part) for part in first["loc"][1:])
    return JSONResponse({"detail": f"{field}: {first['msg']}"}, status_code=422)


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    status: str
    error: str
    topics: int
    questions: int


class Import(BaseModel):
    type: Literal["text", "url"]
    content: str


class Question(BaseModel):
    question: str
    style: Literal["simple", "hints", "exam"] = "simple"
    chat_id: int


class Source(BaseModel):
    file: str
    page: int
    text: str


class MessageOut(BaseModel):
    mine: bool
    text: str
    sources: list[Source]


class ChatOut(BaseModel):
    id: int
    messages: list[MessageOut]


def get_document(doc_id: str, user: User, session: Session) -> Document:
    doc = session.get(Document, doc_id)
    if not doc or doc.user_id != user.id:
        raise HTTPException(404, "Document not found")
    return doc


def get_chat(chat_id: int, user: User, session: Session) -> Chat:
    chat = session.get(Chat, chat_id)
    if not chat or chat.user_id != user.id:
        raise HTTPException(404, "Chat not found")
    return chat


def add_document(data: bytes, filename: str, is_pdf: bool, user: User, session: Session) -> dict:
    """Save the file and answer at once. The worker reads it in the background."""
    sha = hashlib.sha256(data).hexdigest()
    same = session.exec(select(Document).where(Document.user_id == user.id, Document.sha == sha)).first()
    if same and same.status != "failed":
        return {"doc_id": same.id, "filename": same.filename, "already_added": True}

    doc_id = uuid.uuid4().hex[:12]  # never use the user's name as a path
    path = UPLOAD_DIR / f"{doc_id}{'.pdf' if is_pdf else '.txt'}"
    path.write_bytes(data)
    # "new" keeps the worker away until the topics are saved
    doc = Document(id=doc_id, user_id=user.id, filename=filename, path=str(path) if is_pdf else "", sha=sha, status="new")
    session.add(doc)
    session.commit()
    worker.add_topics_now(doc, "" if is_pdf else data.decode("utf-8"), session)
    doc.status = "reading"
    session.add(doc)
    session.commit()
    worker.wake(urgent=True)
    return {"doc_id": doc_id, "filename": filename, "already_added": False}


# Plain "def" (not "async def"): FastAPI runs plain functions in a thread,
# so slow work does not freeze the server.
@app.post("/upload")
def upload(file: UploadFile = File(...), user: User = Depends(current_user), session: Session = Depends(get_session)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 20 MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "Please upload a PDF file")
    return add_document(data, Path(file.filename or "document.pdf").name, True, user, session)


@app.post("/import")
def import_notes(body: Import, user: User = Depends(current_user), session: Session = Depends(get_session)):
    content = body.content.strip()
    if not content:
        raise HTTPException(400, "Nothing to import")
    if len(content) > 200_000:
        raise HTTPException(413, "Text is too long")

    filename, text = " ".join(content.split())[:40], content
    if body.type == "url":
        try:
            filename, text = web.read_page(content)
        except ValueError as error:
            raise HTTPException(400, str(error))
        except OSError:
            raise HTTPException(400, "Could not open that link")
    if not text.strip():
        raise HTTPException(422, "No text found")
    return add_document(text.encode("utf-8"), filename, False, user, session)


@app.get("/documents", response_model=list[DocumentInfo])
def documents(user: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.exec(
        select(Document).where(Document.user_id == user.id).order_by(Document.created_at.desc())
    ).all()
    asked = set(session.exec(select(PracticeQuestion.topic_id).where(PracticeQuestion.user_id == user.id)).all())
    topics: dict[str, list[int]] = {}
    for topic in session.exec(select(Topic).where(Topic.user_id == user.id)).all():
        topics.setdefault(topic.doc_id, []).append(topic.id)
    return [
        DocumentInfo(doc_id=d.id, filename=d.filename, status=d.status, error=d.error,
                     topics=len(topics.get(d.id, [])), questions=len(asked.intersection(topics.get(d.id, []))))
        for d in rows
    ]


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Remove a document with its topics, questions and cards. History is kept."""
    doc = get_document(doc_id, user, session)
    file = Path(doc.path) if doc.path else worker.notes_file(doc)
    # The document goes first: from then on, the worker cannot add topics to it
    session.exec(delete(Document).where(Document.id == doc_id))
    for topic in session.exec(select(Topic).where(Topic.doc_id == doc_id)).all():
        study.remove_topic(topic, session)
    session.commit()
    ai__client.delete_document(doc_id)
    file.unlink(missing_ok=True)
    return {"ok": True}


@app.post("/ask")
def ask_route(body: Question, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """The answer is sent while it is written, one JSON object per line:
    {"reading": "file, page 3"}, {"text": "..."} many times, then {"sources": [...]},
    or {"error": "..."}."""
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "Question is empty")
    chat_id = get_chat(body.chat_id, user, session).id
    names = {d.id: d.filename for d in session.exec(select(Document).where(
        Document.user_id == user.id, Document.status.in_(["topics", "ready"]))).all()}
    if not names:
        raise HTTPException(400, "Attach a PDF on Home first. If you just did, wait until it has been read.")

    def lines():
        answer = ""
        try:
            found, pieces = ai__client.ask_stream(question, list(names), body.style)
            if found:  # shown while the model reads, which is the slow part
                first = found[0]
                yield json.dumps({"reading": f"{names.get(first['doc_id'], 'your notes')}, page {first['page']}"}) + "\n"
            for piece in pieces:
                answer += piece
                yield json.dumps({"text": piece}) + "\n"
        except Exception:
            log.exception("ask failed")
            yield json.dumps({"error": "Could not get an answer. Is Ollama running?"}) + "\n"
            return
        sources = [] if ai__client.is_not_found(answer) else [
            {"file": names.get(s["doc_id"], "Your notes"), "page": s["page"], "text": s["text"]} for s in found
        ]
        with Session(engine) as db:  # the route's own session may be closed by now
            db.add(Message(chat_id=chat_id, mine=True, text=question))
            db.add(Message(chat_id=chat_id, mine=False, text=answer.strip(), sources=json.dumps(sources)))
            db.commit()
        yield json.dumps({"sources": sources}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")


@app.post("/chat-open")
def chat_open(user: User = Depends(current_user)):
    """The Chat page is open: hold background work, so that answers start sooner."""
    ai__client.student_active()
    return {"ok": True}


@app.get("/chats", response_model=list[ChatOut])
def chats(user: User = Depends(current_user), session: Session = Depends(get_session)):
    result = []
    for chat in session.exec(select(Chat).where(Chat.user_id == user.id).order_by(Chat.id)).all():
        rows = session.exec(
            select(Message).where(Message.chat_id == chat.id).order_by(Message.id)
        ).all()
        result.append(ChatOut(id=chat.id, messages=[
            MessageOut(mine=m.mine, text=m.text, sources=json.loads(m.sources)) for m in rows
        ]))
    return result


@app.post("/chats", response_model=ChatOut)
def new_chat(user: User = Depends(current_user), session: Session = Depends(get_session)):
    chat = Chat(user_id=user.id)
    session.add(chat)
    session.commit()
    session.refresh(chat)
    return ChatOut(id=chat.id, messages=[])


@app.delete("/chats/{chat_id}/messages", response_model=ChatOut)
def clear_chat(chat_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    chat = get_chat(chat_id, user, session)
    for message in session.exec(select(Message).where(Message.chat_id == chat.id)).all():
        session.delete(message)
    session.commit()
    return ChatOut(id=chat_id, messages=[])


@app.get("/history")
def history(user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Everything the student asked in Chat or answered in Practice, newest first."""
    items = []
    rows = session.exec(
        select(Message).join(Chat, Chat.id == Message.chat_id)
        .where(Chat.user_id == user.id).order_by(Message.chat_id, Message.id)
    ).all()
    for asked, reply in zip(rows, rows[1:]):
        if asked.mine and not reply.mine and asked.chat_id == reply.chat_id:
            items.append({"id": f"chat-{asked.id}", "kind": "chat", "question": asked.text,
                          "answer": reply.text, "at": asked.created_at})
    for g in session.exec(select(Grade).where(Grade.user_id == user.id)).all():
        items.append({"id": f"practice-{g.id}", "kind": "practice", "question": g.question or g.topic,
                      "answer": g.answer, "topic": g.topic, "score": g.score, "feedback": g.feedback,
                      "at": g.created_at})
    items.sort(key=lambda item: str(item["at"] or ""), reverse=True)
    for item in items:
        if item["at"]:  # saved in UTC; say so, or the browser shows the wrong time
            item["at"] = item["at"].replace(tzinfo=timezone.utc).isoformat()
    return items
