"""Stand-ins for the AI code. Used only when TUTOR_FAKE_AI=1."""
import threading

interrupt = threading.Event()


class Paused(Exception):
    pass


def warm_up():
    pass


def student_active():
    pass


def is_student_active():
    return False


def ingest_pdf(path, doc_id):
    return 1


def ingest_text(text, doc_id):
    return 1


def delete_document(doc_id):
    pass


def ask_stream(question, doc_ids=None, style="simple"):
    sources = [{"doc_id": doc_ids[0], "page": 1, "text": "fake source"}]
    return sources, iter(["This is ", "a fake answer"])


def is_not_found(answer):
    return answer.startswith("Not found")


def quick_topics(path, text):
    return []


def find_topics(path, text):
    return ["Fake topic one", "Fake topic two"]


def make_question(topic, doc_id, used=(), background=False):
    return {"question": f"Fake question {len(used) + 1} about {topic}?", "hint": "Fake hint", "answer": "Fake answer"}


def grade_answer(question, correct, answer):
    return {"score": 50, "feedback": "Fake feedback"}
