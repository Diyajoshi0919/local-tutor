"""The only file that talks to the AI code.

ai/rag.py       : ask_stream, is_not_found, ingest_pdf, ingest_text
ai/tutor.py     : quick_topics, find_topics, make_question, grade_answer
ai/vector_db.py : delete_document
TUTOR_FAKE_AI=1 gives fake answers, for tests and screen work without Ollama.
"""
import os

USING_FAKE = os.getenv("TUTOR_FAKE_AI") == "1"

if USING_FAKE:
    from backend.fake_ai import (  # noqa: F401
        Paused, ask_stream, delete_document, find_topics, grade_answer, ingest_pdf,
        ingest_text, interrupt, is_not_found, is_student_active, make_question, quick_topics,
        student_active, warm_up,
    )
else:
    from ai.generator import interrupt, is_student_active, student_active, warm_up  # noqa: F401
    from ai.rag import ask_stream, ingest_pdf, ingest_text, is_not_found  # noqa: F401
    from ai.tutor import Paused, find_topics, grade_answer, make_question, quick_topics  # noqa: F401
    from ai.vector_db import delete_document  # noqa: F401

print("AI mode:", "FAKE" if USING_FAKE else "REAL")
