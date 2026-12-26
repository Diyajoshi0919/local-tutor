"""Syllabus, practice, progress and revision routes."""
import json
import logging
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from backend import ai__client
from backend.database import get_session
from backend.models import Card, Grade, Syllabus

router = APIRouter()
log = logging.getLogger("uvicorn.error")


class Unit(BaseModel):
    name: str
    topics: list[str]


class GradeRequest(BaseModel):
    topic: str
    question: str | None = None
    answer: str


class Review(BaseModel):
    rating: Literal["again", "good", "easy"]


def read_syllabus(session: Session) -> list[dict]:
    row = session.get(Syllabus, 1)
    return json.loads(row.data) if row else []


@router.get("/syllabus", response_model=list[Unit])
def get_syllabus(session: Session = Depends(get_session)):
    return read_syllabus(session)


@router.put("/syllabus", response_model=list[Unit])
def put_syllabus(units: list[Unit], session: Session = Depends(get_session)):
    row = session.get(Syllabus, 1) or Syllabus()
    row.data = json.dumps([u.model_dump() for u in units])
    session.add(row)
    session.commit()
    return units


@router.get("/question")
def question(topic: str):
    if ai__client.make_question:
        try:
            return ai__client.make_question(topic)
        except Exception:
            log.exception("make_question failed")
            raise HTTPException(500, "Could not make a question. Is Ollama running?")
    return {"question": f"Explain {topic} in your own words.",
            "hint": "Start with what it is, then give one example."}


@router.post("/grade")
def grade(body: GradeRequest, session: Session = Depends(get_session)):
    if not body.answer.strip():
        raise HTTPException(400, "Answer is empty")
    if not ai__client.grade_answer:
        raise HTTPException(503, "Grading is not ready yet")  # never invent a score
    asked = body.question or f"Explain {body.topic} in your own words."
    try:
        result = ai__client.grade_answer(body.topic, asked, body.answer)
        score = max(0, min(100, int(result["score"])))
        feedback = str(result["feedback"])
    except Exception:
        log.exception("grade_answer failed")
        raise HTTPException(500, "Could not check your answer. Is Ollama running?")
    session.add(Grade(topic=body.topic, score=score))
    session.commit()
    return {"score": score, "feedback": feedback}


def progress_list(session: Session) -> list[dict]:
    """Average score for each syllabus unit (or the topic, if it has no unit)."""
    unit_of = {t: u["name"] for u in read_syllabus(session) for t in u["topics"]}
    scores: dict[str, list[int]] = {}
    for g in session.exec(select(Grade)).all():
        scores.setdefault(unit_of.get(g.topic, g.topic), []).append(g.score)
    return [{"name": name, "score": round(sum(s) / len(s))} for name, s in scores.items()]


@router.get("/progress")
def progress(session: Session = Depends(get_session)):
    return progress_list(session)


@router.get("/today")
def today(session: Session = Depends(get_session)):
    due = session.exec(select(Card).where(Card.due <= date.today())).all()
    scores = progress_list(session)
    return {
        "questions": 1 if any(u["topics"] for u in read_syllabus(session)) else 0,
        "cards_due": len(due),
        "weakest": min(scores, key=lambda s: s["score"]) if scores else None,
    }


@router.get("/cards")
def cards(session: Session = Depends(get_session)):
    rows = session.exec(select(Card).order_by(Card.due, Card.id)).all()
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
def review(card_id: int, body: Review, session: Session = Depends(get_session)):
    card = session.get(Card, card_id)
    if not card:
        raise HTTPException(404, "Card not found")
    sm2(card, body.rating)
    session.add(card)
    session.commit()
    return {"due": card.due.isoformat()}
