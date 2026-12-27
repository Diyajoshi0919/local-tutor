import json
import os
import sqlite3
import tempfile
from datetime import date, timedelta

# Set before importing the app: a throwaway database, fake AI, and no background thread.
DATA = os.environ["TUTOR_DATA_DIR"] = tempfile.mkdtemp()
os.environ["TUTOR_FAKE_AI"] = "1"
os.environ["TUTOR_NO_WORKER"] = "1"

# Start from a database made by the version before accounts, to test the upgrade.
with sqlite3.connect(os.path.join(DATA, "tutor.db")) as old:
    old.executescript("""
        CREATE TABLE document (id VARCHAR PRIMARY KEY, filename VARCHAR NOT NULL, path VARCHAR NOT NULL,
                               chunks INTEGER NOT NULL, created_at DATETIME NOT NULL);
        INSERT INTO document VALUES ('old1', 'old.pdf', '', 3, '2026-12-01 10:00:00');
        CREATE TABLE grade (id INTEGER PRIMARY KEY, topic VARCHAR NOT NULL, score INTEGER NOT NULL);
        CREATE TABLE chat (id INTEGER PRIMARY KEY);
    """)

import pytest
from fastapi.testclient import TestClient

from backend import ai__client, worker
from backend.main import app

PASSWORD = "test-password"
PDF = b"%PDF-1.4 "
names = (f"user{n}" for n in range(1000))


def log_in_new(c, name):
    r = c.post("/auth/register", json={"username": name, "password": PASSWORD})
    assert r.status_code == 200
    return c


@pytest.fixture(scope="session", autouse=True)
def first_account():
    """The first account must get the data that was saved before accounts existed."""
    with TestClient(app) as c:
        log_in_new(c, "first")
        assert [d["filename"] for d in c.get("/documents").json()] == ["old.pdf"]
        work()
        assert c.get("/syllabus").json()[0]["topics"]


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield log_in_new(c, next(names))


@pytest.fixture
def other():
    with TestClient(app) as c:
        yield log_in_new(c, next(names))


def work():
    while worker.run_once():
        pass


def add_pdf(c, content=b"one", name="notes.pdf"):
    r = c.post("/upload", files={"file": (name, PDF + content, "application/pdf")})
    assert r.status_code == 200
    return r.json()


def ask(c, text="hi", style="simple"):
    chat_id = c.post("/chats").json()["id"]
    r = c.post("/ask", json={"question": text, "style": style, "chat_id": chat_id})
    assert r.status_code == 200
    return chat_id, [json.loads(line) for line in r.text.splitlines()]


def test_login_is_needed():
    with TestClient(app) as c:
        for path in ("/documents", "/chats", "/syllabus", "/question", "/progress", "/today", "/cards", "/history"):
            assert c.get(path).status_code == 401


def test_log_out_and_in(client):
    name = client.get("/auth/me").json()["username"]
    old_cookie = client.cookies.get("tutor_login")
    client.post("/auth/logout")
    client.cookies.set("tutor_login", old_cookie)
    assert client.get("/auth/me").status_code == 401  # the old login is really gone
    client.cookies.clear()
    assert client.post("/auth/login", json={"username": name, "password": "wrong-password"}).status_code == 401
    assert client.post("/auth/login", json={"username": "nobody", "password": PASSWORD}).status_code == 401
    assert client.post("/auth/login", json={"username": name.upper(), "password": PASSWORD}).status_code == 200
    assert client.post("/auth/register", json={"username": name, "password": PASSWORD}).status_code == 409


def test_upload_becomes_syllabus_and_questions(client):
    doc = add_pdf(client)
    assert client.get("/documents").json()[0]["status"] == "reading"
    assert client.get("/question").json() is None
    work()
    info = client.get("/documents").json()[0]
    assert (info["status"], info["topics"], info["questions"]) == ("ready", 2, 2)
    unit = client.get("/syllabus").json()[0]
    assert unit["doc_id"] == doc["doc_id"] and unit["name"] == "notes.pdf"
    question = client.get("/question", params={"topic_id": unit["topics"][1]["id"]}).json()
    assert question["topic"] == "Fake topic two" and question["file"] == "notes.pdf"
    assert "answer" not in question


def test_same_pdf_is_added_once(client):
    add_pdf(client)
    assert add_pdf(client)["already_added"]
    assert len(client.get("/documents").json()) == 1


def test_upload_rejects_non_pdf(client):
    assert client.post("/upload", files={"file": ("a.txt", b"hello", "text/plain")}).status_code == 400


def test_unreadable_pdf_says_why(client, monkeypatch):
    monkeypatch.setattr(ai__client, "ingest_pdf", lambda path, doc_id: 0)
    add_pdf(client)
    work()
    doc = client.get("/documents").json()[0]
    assert doc["status"] == "failed" and "scanned" in doc["error"]


def test_worker_continues_after_ollama_was_off(client, monkeypatch):
    def off(path, doc_id):
        raise ConnectionError
    with monkeypatch.context() as m:
        m.setattr(ai__client, "ingest_pdf", off)
        add_pdf(client)
        with pytest.raises(ConnectionError):
            worker.run_once()
    assert "Ollama" in client.get("/documents").json()[0]["error"]
    work()
    doc = client.get("/documents").json()[0]
    assert doc["status"] == "ready" and doc["error"] == ""


def test_ask_streams_and_is_saved(client):
    add_pdf(client)
    work()
    chat_id, lines = ask(client, "What is this?", "exam")
    assert "".join(line.get("text", "") for line in lines) == "This is a fake answer"
    assert lines[0] == {"reading": "notes.pdf, page 1"}
    assert lines[-1]["sources"][0]["file"] == "notes.pdf"
    chat = client.get("/chats").json()[0]
    assert [m["mine"] for m in chat["messages"]] == [True, False]
    assert client.delete(f"/chats/{chat_id}/messages").json()["messages"] == []


def test_ask_errors(client, monkeypatch):
    chat_id = client.post("/chats").json()["id"]
    r = client.post("/ask", json={"question": "hi", "chat_id": chat_id})
    assert r.status_code == 400 and "PDF" in r.json()["detail"]
    r = client.post("/ask", json={"question": "hi", "style": "loud", "chat_id": chat_id})
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)
    add_pdf(client)
    work()

    def off(*args):
        raise ConnectionError
    monkeypatch.setattr(ai__client, "ask_stream", off)
    assert "Ollama" in ask(client)[1][-1]["error"]


def test_import_text_and_block_local_links(client):
    assert client.post("/import", json={"type": "text", "content": "notes"}).json()["filename"] == "notes"
    r = client.post("/import", json={"type": "url", "content": "http://127.0.0.1:8000/docs"})
    assert r.status_code == 400
    work()
    assert client.get("/documents").json()[0]["status"] == "ready"


def test_practice_progress_and_history(client):
    add_pdf(client)
    work()
    ask(client, "What is a key?")
    assert client.get("/today").json()["questions"] == 2
    question = client.get("/question").json()
    result = client.post("/grade", json={"question_id": question["id"], "answer": "my answer"}).json()
    assert result["score"] == 50 and result["correct"] == "Fake answer"
    assert client.get("/progress").json()[0]["name"] == question["topic"]
    assert client.get("/today").json()["questions"] == 1
    assert client.get("/question").json()["id"] != question["id"]
    newest, oldest = client.get("/history").json()
    assert (newest["kind"], newest["answer"], newest["score"]) == ("practice", "my answer", 50)
    assert (oldest["kind"], oldest["question"]) == ("chat", "What is a key?")
    assert newest["at"].endswith("+00:00") and newest["at"].count("+") == 1

    # Deleting the PDF removes its topics and cards, but history stays
    client.delete(f"/documents/{client.get('/documents').json()[0]['doc_id']}")
    assert client.get("/syllabus").json() == client.get("/cards").json() == client.get("/progress").json() == []
    assert len(client.get("/history").json()) == 2


def test_new_question_and_own_topic(client):
    doc_id = add_pdf(client)["doc_id"]
    work()
    topic = client.post("/topics", json={"doc_id": doc_id, "name": "  My topic "}).json()
    assert topic["name"] == "My topic"
    first = client.get("/question", params={"topic_id": topic["id"]}).json()  # written on the spot
    second = client.get("/question", params={"topic_id": topic["id"], "new": True}).json()
    assert first["id"] != second["id"] and "question 2" in second["question"]
    assert client.delete(f"/topics/{topic['id']}").status_code == 200
    assert client.get("/question", params={"topic_id": topic["id"]}).status_code == 404


def test_users_cannot_see_each_other(client, other):
    doc_id = add_pdf(client)["doc_id"]
    work()
    chat_id, _ = ask(client)
    topic_id = client.get("/syllabus").json()[0]["topics"][0]["id"]
    question_id = client.get("/question").json()["id"]
    card_id = client.get("/cards").json()[0]["id"]
    for path in ("/documents", "/chats", "/syllabus", "/cards", "/history", "/progress"):
        assert other.get(path).json() == []
    assert other.delete(f"/documents/{doc_id}").status_code == 404
    assert other.delete(f"/topics/{topic_id}").status_code == 404
    assert other.post("/topics", json={"doc_id": doc_id, "name": "x"}).status_code == 404
    assert other.get("/question", params={"topic_id": topic_id}).status_code == 404
    assert other.post("/grade", json={"question_id": question_id, "answer": "x"}).status_code == 404
    assert other.post("/ask", json={"question": "x", "chat_id": chat_id}).status_code == 404
    assert other.delete(f"/chats/{chat_id}/messages").status_code == 404
    assert other.post(f"/cards/{card_id}/review", json={"rating": "good"}).status_code == 404


def test_card_review_uses_sm2(client):
    add_pdf(client)
    work()
    url = f"/cards/{client.get('/cards').json()[0]['id']}/review"
    today = date.today()
    assert client.post(url, json={"rating": "good"}).json()["due"] == str(today + timedelta(days=1))
    assert client.post(url, json={"rating": "good"}).json()["due"] == str(today + timedelta(days=6))
    assert client.post(url, json={"rating": "again"}).json()["due"] == str(today + timedelta(days=1))


@pytest.mark.parametrize("what", ["document", "topic"])
def test_deleting_while_a_question_is_written(client, monkeypatch, what):
    doc_id = add_pdf(client)["doc_id"]
    worker.run_once()  # read
    worker.run_once()  # find topics
    topic_id = client.get("/syllabus").json()[0]["topics"][0]["id"]

    def slow(topic, doc, used=(), background=False):
        client.delete(f"/documents/{doc_id}" if what == "document" else f"/topics/{topic_id}")
        return {"question": "late", "hint": "h", "answer": "a"}
    with monkeypatch.context() as m:
        m.setattr(ai__client, "make_question", slow)
        worker.run_once()
    assert client.get("/question").json() is None
    assert client.get("/cards").json() == []


def test_leftover_question_does_not_break_practice(client):
    from sqlmodel import Session, select
    from backend.database import create_tables, engine
    from backend.models import PracticeQuestion
    user_id = client.get("/auth/me").json()["id"]
    with Session(engine) as session:
        session.add(PracticeQuestion(user_id=user_id, topic_id=99999, question="q", hint="h", answer="a"))
        session.commit()
    assert client.get("/question").json() is None
    create_tables()  # runs at every start, and cleans up
    with Session(engine) as session:
        assert not session.exec(select(PracticeQuestion).where(PracticeQuestion.topic_id == 99999)).first()


def test_syllabus_is_ready_right_after_upload(client, monkeypatch):
    monkeypatch.setattr(ai__client, "quick_topics", lambda path, text: ["Heading A", "Heading B"])
    add_pdf(client)
    unit = client.get("/syllabus").json()[0]  # the worker has not run yet
    assert unit["status"] == "reading" and [t["name"] for t in unit["topics"]] == ["Heading A", "Heading B"]
    r = client.get("/question", params={"topic_id": unit["topics"][0]["id"]})
    assert r.status_code == 409 and "still being read" in r.json()["detail"]
    work()
    unit = client.get("/syllabus").json()[0]
    assert unit["status"] == "ready" and len(unit["topics"]) == 2  # not added twice
    assert client.get("/documents").json()[0]["questions"] == 2


def test_no_background_questions_while_student_is_active(client, monkeypatch):
    add_pdf(client)
    worker.run_once()  # read
    worker.run_once()  # find topics
    with monkeypatch.context() as m:
        m.setattr(ai__client, "is_student_active", lambda: True)
        with pytest.raises(ai__client.Paused):
            worker.run_once()
        doc = add_pdf(client, b"two", "second.pdf")  # a new PDF is still read
        assert worker.run_once()
    assert client.get("/documents").json()[0]["doc_id"] == doc["doc_id"]
    assert client.get("/documents").json()[0]["status"] != "reading"
    work()
    assert client.get("/today").json()["questions"] == 4
