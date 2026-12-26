"""The only file that talks to the AI code.

ai/rag.py    : ask, ingest_pdf, ingest_text
ai/tutor.py  : make_question, grade_answer, make_cards  (not written yet)
TUTOR_FAKE_AI=1 gives fake answers, for tests and screen work.
"""
import os


def _fake_ingest_pdf(path: str, doc_id: str) -> int:
    return 1


def _fake_ingest_text(text: str, doc_id: str) -> int:
    return 1


def _fake_ask(question: str, doc_id: str | None = None, style: str = "simple") -> dict:
    return {
        "answer": "This is a fake answer",
        "sources": [{"doc_id": None, "page": 1, "text": "fake source"}],
    }


ingest_pdf, ingest_text, ask = _fake_ingest_pdf, _fake_ingest_text, _fake_ask
make_question = grade_answer = make_cards = None
USING_FAKE = True

if os.getenv("TUTOR_FAKE_AI") != "1":
    from ai.rag import ask, ingest_pdf, ingest_text
    USING_FAKE = False
    try:
        import ai.tutor as _tutor
    except ModuleNotFoundError as e:
        if e.name != "ai.tutor":
            raise
    else:
        make_question = getattr(_tutor, "make_question", None)
        grade_answer = getattr(_tutor, "grade_answer", None)
        make_cards = getattr(_tutor, "make_cards", None)

print("AI mode:", "FAKE" if USING_FAKE else "REAL (ai/rag.py)")
