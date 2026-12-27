import os
import platform
import threading
import time
from contextlib import contextmanager

from ai.embeddings import client

NOT_FOUND = "Not found in your notes"

# To use another model, set TUTOR_MODEL (and run "ollama pull" for it).
# A smaller one such as llama3.2:1b is faster but less accurate.
CHAT_MODEL = os.getenv("TUTOR_MODEL", "llama3.2")
KEEP_ALIVE = "30m"  # keep the model in memory between questions

# Every call must use the same OPTIONS: Ollama reloads the model when they change.
OPTIONS = {}
if os.getenv("TUTOR_THREADS"):
    OPTIONS["num_thread"] = int(os.environ["TUTOR_THREADS"])
elif platform.machine().lower() in ("arm64", "aarch64"):
    OPTIONS["num_thread"] = os.cpu_count()  # Ollama uses only half the cores here

STYLES = {
    "simple": "Explain in simple words, as if to a beginner. Use at most 80 words.",
    "hints": "Do not give the full answer. Give two or three short hints that help the student work it out.",
    "exam": "Write an exam-style answer: a definition first, then the key points as a numbered list. Use at most 150 words.",
}

# Work done for a student goes first. Ollama cannot stop while it reads a prompt, so
# background work must not even start while a student is likely to ask something.
QUIET_SECONDS = 45
_waiting = 0
_quiet_until = 0.0
_lock = threading.Lock()


@contextmanager
def student_waiting():
    global _waiting
    student_active()
    with _lock:
        _waiting += 1
    try:
        yield
    finally:
        with _lock:
            _waiting -= 1
        student_active()


def student_active():
    """Hold background work for a while. The Chat page calls this while it is open."""
    global _quiet_until
    _quiet_until = time.monotonic() + QUIET_SECONDS


def is_student_waiting():
    """An answer is being written right now."""
    return _waiting > 0


def is_student_active():
    return _waiting > 0 or time.monotonic() < _quiet_until


# Set when something more urgent than practice questions arrives, such as a new PDF.
interrupt = threading.Event()


def warm_up():
    """Load the model before the first question."""
    client.generate(model=CHAT_MODEL, prompt="", keep_alive=KEEP_ALIVE, options=OPTIONS)


def stream_answer(question, retrieved_chunks, style="simple"):
    """Give the answer piece by piece, as the model writes it."""

    # Check whether relevant information was retrieved
    if not retrieved_chunks:
        yield NOT_FOUND
        return

    # Combine retrieved chunks into context
    context = "\n\n".join(chunk["text"] for chunk in retrieved_chunks)

    # The fixed part comes first, so Ollama can reuse its work on it
    prompt = f"""You are a helpful AI study tutor.
Answer the student's question using ONLY the notes below.
If the answer is not in the notes, reply with exactly: {NOT_FOUND}
{STYLES.get(style, STYLES["simple"])}

Notes:
{context}

Student's question: {question}

Answer:"""

    with student_waiting():
        for part in client.generate(
            model=CHAT_MODEL,
            prompt=prompt,
            stream=True,
            keep_alive=KEEP_ALIVE,
            options={**OPTIONS, "num_predict": 400},
        ):
            yield part["response"]


def generate_answer(question, retrieved_chunks, style="simple"):
    return "".join(stream_answer(question, retrieved_chunks, style))
