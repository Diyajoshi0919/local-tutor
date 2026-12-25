"""The only file that talks to Member A's code.

If ai/rag.py does not exist yet (or TUTOR_FAKE_AI=1), fake answers are used.
"""
import os


def _fake_ingest_pdf(path: str, doc_id: str) -> int:
    return 1


def _fake_ask(question: str, doc_id: str | None = None) -> dict:
    return {"answer": "This is a fake answer", "sources": [{"page": 1, "text": "fake source"}]}


ingest_pdf, ask, USING_FAKE = _fake_ingest_pdf, _fake_ask, True

if os.getenv("TUTOR_FAKE_AI") != "1":
    try:
        from ai.rag import ask, ingest_pdf
        USING_FAKE = False
    except ModuleNotFoundError as e:
        # Only fall back if Member A's file is missing. A missing library
        # (e.g. chromadb not installed) must still show up as an error.
        if e.name not in ("ai", "ai.rag"):
            raise

print("AI mode:", "FAKE" if USING_FAKE else "REAL (ai/rag.py)")
