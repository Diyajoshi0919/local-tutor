"""Syllabus, practice, progress and revision routes."""
import logging
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, delete, select

from backend import ai__client, worker
from backend.auth import current_user
from backend.database import get_session
from backend.models import Card, Document, Grade, PracticeQuestion, Topic, User

router = APIRouter()
log = logging.getLogger("uvicorn.error")


class NewTopic(BaseModel):
    doc_id: str
    name: str


class GradeRequest(BaseModel):
    question_id: int
    answer: str


class Review(BaseModel):
    rating: Literal["again", "good", "easy"]


def get_topic(topic_id: int, user: User, session: Session) -> Topic:
    topic = session.get(Topic, topic_id)
    if not topic or topic.user_id != user.id:
        raise HTTPException(404, "Topic not found")
    return topic


def remove_topic(topic: Topic, session: Session) -> None:
    """Remove a topic with its questions and cards. Old answers stay in the history."""
    # The topic goes first: from then on, the worker cannot add a question to it
    session.exec(delete(Topic).where(Topic.id == topic.id))
    for table in (PracticeQuestion, Card):
        session.exec(delete(table).where(table.topic_id == topic.id))
    for grade in session.exec(select(Grade).where(Grade.topic_id == topic.id)).all():
        grade.topic_id = grade.question_id = None
        session.add(grade)


@router.get("/syllabus")
def get_syllabus(user: User = Depends(current_user), session: Session = Depends(get_session)):
    """One unit for each document, with the topics found in it."""
    topics: dict[str, list[dict]] = {}
    for t in session.exec(select(Topic).where(Topic.user_id == user.id).order_by(Topic.id)).all():
        topics.setdefault(t.doc_id, []).append({"id": t.id, "name": t.name})
    docs = session.exec(select(Document).where(Document.user_id == user.id).order_by(Document.created_at.desc())).all()
    return [{"doc_id": d.id, "name": d.filename, "status": d.status, "topics": topics.get(d.id, [])} for d in docs]


@router.post("/topics")
def add_topic(body: NewTopic, user: User = Depends(current_user), session: Session = Depends(get_session)):
    name = " ".join(body.name.split())[:80]
    doc = session.get(Document, body.doc_id)
    if not doc or doc.user_id != user.id:
        raise HTTPException(404, "Document not found")
    if not name:
        raise HTTPException(400, "Topic is empty")
    topic = Topic(user_id=user.id, doc_id=doc.id, name=name)
    session.add(topic)
    session.commit()
    session.refresh(topic)
    worker.wake()
    return {"id": topic.id, "name": topic.name}


@router.delete("/topics/{topic_id}")
def delete_topic(topic_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    remove_topic(get_topic(topic_id, user, session), session)
    session.commit()
    return {"ok": True}


def unanswered(user: User, session: Session) -> list[PracticeQuestion]:
    done = select(Grade.question_id).where(Grade.user_id == user.id, Grade.question_id != None)  # noqa: E711
    return session.exec(
        select(PracticeQuestion).join(Topic, Topic.id == PracticeQuestion.topic_id)
        .where(PracticeQuestion.user_id == user.id, PracticeQuestion.id.not_in(done))
        .order_by(PracticeQuestion.topic_id, PracticeQuestion.id)
    ).all()


@router.get("/question")
def question(topic_id: int | None = None, new: bool = False,
             user: User = Depends(current_user), session: Session = Depends(get_session)):
    """A prepared question when there is one, which is quick. Otherwise one is written now.
    With no topic, this gives the next prepared question, or null."""
    if topic_id is None:
        ready = unanswered(user, session)
        if not ready:
            return None
        found, topic = ready[0], session.get(Topic, ready[0].topic_id)
    else:
        topic = get_topic(topic_id, user, session)
        doc = session.get(Document, topic.doc_id)
        if doc.status in ("new", "reading"):
            raise HTTPException(409, "This PDF is still being read. Try again in about half a minute.")
        earlier = session.exec(select(PracticeQuestion).where(PracticeQuestion.topic_id == topic.id)
                               .order_by(PracticeQuestion.id)).all()
        fresh = [q for q in unanswered(user, session) if q.topic_id == topic.id]
        if earlier and not new:
            found = fresh[0] if fresh else earlier[-1]
        else:
            try:
                made = ai__client.make_question(topic.name, topic.doc_id, [q.question for q in earlier[-3:]])
            except Exception:
                log.exception("make_question failed")
                raise HTTPException(500, "Could not make a question. Is Ollama running?")
            found = worker.save_question(topic, made, session)
            if not found:
                raise HTTPException(404, "This topic was removed")
    doc = session.get(Document, topic.doc_id)
    return {"id": found.id, "topic_id": topic.id, "topic": topic.name, "file": doc.filename if doc else "",
            "question": found.question, "hint": found.hint}


@router.post("/grade")
def grade(body: GradeRequest, user: User = Depends(current_user), session: Session = Depends(get_session)):
    answer = body.answer.strip()
    if not answer:
        raise HTTPException(400, "Answer is empty")
    asked = session.get(PracticeQuestion, body.question_id)
    if not asked or asked.user_id != user.id:
        raise HTTPException(404, "Question not found")
    topic = get_topic(asked.topic_id, user, session)
    try:
        result = ai__client.grade_answer(asked.question, asked.answer, answer)
        score = max(0, min(100, int(result["score"])))
        feedback = str(result["feedback"])
    except Exception:
        log.exception("grade_answer failed")
        raise HTTPException(500, "Could not check your answer. Is Ollama running?")
    session.add(Grade(user_id=user.id, topic_id=topic.id, question_id=asked.id, topic=topic.name,
                      question=asked.question, answer=answer, feedback=feedback, score=score))
    session.commit()
    return {"score": score, "feedback": feedback, "correct": asked.answer}


def progress_list(user: User, session: Session) -> list[dict]:
    """Average score for each topic that is still in the syllabus."""
    scores: dict[int, list[int]] = {}
    for g in session.exec(select(Grade).where(Grade.user_id == user.id, Grade.topic_id != None)).all():  # noqa: E711
        scores.setdefault(g.topic_id, []).append(g.score)
    names = {t.id: t.name for t in session.exec(select(Topic).where(Topic.user_id == user.id)).all()}
    return [{"topic_id": i, "name": names[i], "score": round(sum(s) / len(s))} for i, s in scores.items() if i in names]


@router.get("/progress")
def progress(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return progress_list(user, session)


@router.get("/today")
def today(user: User = Depends(current_user), session: Session = Depends(get_session)):
    due = session.exec(select(Card).where(Card.user_id == user.id, Card.due <= date.today())).all()
    scores = progress_list(user, session)
    return {
        "questions": len(unanswered(user, session)),
        "cards_due": len(due),
        "weakest": min(scores, key=lambda s: s["score"]) if scores else None,
    }


@router.get("/cards")
def cards(user: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.exec(select(Card).where(Card.user_id == user.id).order_by(Card.due, Card.id)).all()
    return [{"id": c.id, "q": c.q, "a": c.a, "due": c.due.isoformat()} for c in rows]


def sm2(card: Card, rating: str) -> None:
    """The SM-2 spaced repetition rule."""
    quality = {"again": 1, "good": 4, "easy": 5}[rating]
    if quality < 3:
        card.reps, card.interval = 0, 1
    else:
        if card.reps == 0:
            card.interval = 1
        elif card.reps == 1:
            card.interval = 6
        else:
            card.interval = round(card.interval * card.ease)
        card.reps += 1
        miss = 5 - quality
        card.ease = max(1.3, card.ease + 0.1 - miss * (0.08 + miss * 0.02))
    card.due = date.today() + timedelta(days=card.interval)


@router.post("/cards/{card_id}/review")
def review(card_id: int, body: Review, user: User = Depends(current_user), session: Session = Depends(get_session)):
    card = session.get(Card, card_id)
    if not card or card.user_id != user.id:
        raise HTTPException(404, "Card not found")
    sm2(card, body.rating)
    session.add(card)
    session.commit()
    return {"due": card.due.isoformat()}
