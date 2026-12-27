"""Background work: read new documents, find their topics, prepare questions.

Topics that come from headings are saved during the upload (see add_topics_now),
so the syllabus is there at once. The model is asked only when there are no headings.

What is left to do is read from the database, so work continues after a restart.
A student's own question always goes first (see student_active in ai/generator.py).
"""
import logging
import threading
import time
from collections import Counter
from pathlib import Path

from sqlmodel import Session, select, update

from backend import ai__client
from backend.database import engine
from backend.models import Card, Document, PracticeQuestion, Topic

log = logging.getLogger("uvicorn.error")
_wake = threading.Event()
_failures = Counter()  # topic id -> failed tries


def wake(urgent: bool = False) -> None:
    """Look for work now. urgent also stops a practice question that is being written."""
    if urgent:
        ai__client.interrupt.set()
    _wake.set()


def notes_file(doc: Document) -> Path:
    from backend.database import UPLOAD_DIR
    return UPLOAD_DIR / f"{doc.id}.txt"


def _lock(table, row_id, session: Session) -> bool:
    """Is this row still there? The harmless update also makes other changes wait
    until we commit, so the row cannot be deleted in between."""
    return session.exec(update(table).where(table.id == row_id).values(id=row_id)).rowcount > 0


def save_question(topic: Topic, made: dict, session: Session) -> PracticeQuestion | None:
    """Save a practice question. It is also a flashcard.
    None means the topic was deleted while the question was being written."""
    if not _lock(Topic, topic.id, session):
        session.rollback()
        return None
    question = PracticeQuestion(user_id=topic.user_id, topic_id=topic.id,
                                question=made["question"], hint=made["hint"], answer=made["answer"])
    session.add(question)
    session.add(Card(user_id=topic.user_id, topic_id=topic.id, q=made["question"], a=made["answer"]))
    session.commit()
    session.refresh(question)
    return question


def add_topics_now(doc: Document, text: str, session: Session) -> None:
    """Fill the syllabus from the headings. A failure must not fail the upload."""
    try:
        names = ai__client.quick_topics(doc.path or None, text)
    except Exception:
        log.exception("quick_topics failed")
        names = []
    for name in names:
        session.add(Topic(user_id=doc.user_id, doc_id=doc.id, name=name))
    session.commit()


def _still_there(doc_id: str) -> bool:
    with Session(engine) as session:
        return session.get(Document, doc_id) is not None


def _update(doc_id: str, **changes) -> None:
    with Session(engine) as session:
        doc = session.get(Document, doc_id)
        if doc:  # it can be deleted while we work on it
            for name, value in changes.items():
                setattr(doc, name, value)
            session.add(doc)
            session.commit()


def _read(doc: Document) -> None:
    ai__client.delete_document(doc.id)  # a restart can leave it half read
    if doc.path:
        chunks = ai__client.ingest_pdf(doc.path, doc.id)
    else:
        chunks = ai__client.ingest_text(notes_file(doc).read_text(encoding="utf-8"), doc.id)
    if not chunks:
        raise ValueError("No text found (is it a scanned image?)")
    if not _still_there(doc.id):
        ai__client.delete_document(doc.id)
        return
    _update(doc.id, chunks=chunks, status="topics", error="")


def _find_topics(doc: Document) -> None:
    text = "" if doc.path or not notes_file(doc).exists() else notes_file(doc).read_text(encoding="utf-8")
    with Session(engine) as session:
        has_topics = session.exec(select(Topic).where(Topic.doc_id == doc.id)).first() is not None
    names = []
    if not has_topics:
        path = doc.path or None
        names = (ai__client.quick_topics(path, text) or ai__client.find_topics(path, text)
                 or [Path(doc.filename).stem])
    with Session(engine) as session:
        if _lock(Document, doc.id, session):
            fresh = session.get(Document, doc.id)
            for name in names:
                session.add(Topic(user_id=doc.user_id, doc_id=doc.id, name=name))
            fresh.status, fresh.error = "ready", ""
            session.add(fresh)
            session.commit()


def _next_topic() -> Topic | None:
    """The first topic without a question, newest document first."""
    with Session(engine) as session:
        done = select(PracticeQuestion.topic_id)
        rows = session.exec(
            select(Topic).join(Document, Document.id == Topic.doc_id)
            .where(Topic.id.not_in(done), Document.status == "ready").order_by(Document.created_at.desc(), Topic.id)
        ).all()
    return next((t for t in rows if _failures[t.id] < 3), None)


def run_once() -> bool:
    """Do one piece of work. False means there is nothing left to do."""
    with Session(engine) as session:
        doc = session.exec(
            select(Document).where(Document.user_id != None, Document.status.in_(["reading", "topics"]))  # noqa: E711
            .order_by(Document.created_at.desc())
        ).first()
    if doc:
        try:
            _read(doc) if doc.status == "reading" else _find_topics(doc)
        except ValueError as error:
            _update(doc.id, status="failed", error=str(error))
        except ai__client.Paused:
            raise
        except Exception:
            _update(doc.id, error="Waiting for Ollama. Is it running?")
            raise
        return True

    topic = _next_topic()
    if not topic:
        return False
    if ai__client.is_student_active():
        raise ai__client.Paused
    try:
        made = ai__client.make_question(topic.name, topic.doc_id, background=True)
    except ai__client.Paused:
        raise
    except Exception:
        _failures[topic.id] += 1
        raise
    with Session(engine) as session:
        # The student may have got a question for this topic meanwhile
        taken = session.exec(select(PracticeQuestion).where(PracticeQuestion.topic_id == topic.id)).first()
        if not taken:
            save_question(topic, made, session)
    return True


def _loop() -> None:
    try:
        ai__client.warm_up()
    except Exception:
        log.warning("Could not load the AI model. Is Ollama running?")
    while True:
        _wake.clear()
        ai__client.interrupt.clear()
        try:
            if not run_once():
                _wake.wait(60)
        except ai__client.Paused:
            _wake.wait(1)
        except Exception:
            log.exception("Background work failed, trying again soon")
            time.sleep(20)


def start() -> None:
    threading.Thread(target=_loop, daemon=True).start()
