import os
import tempfile
from datetime import date, timedelta

# Set before importing the app: use a throwaway database and fake AI.
os.environ["TUTOR_DATA_DIR"] = tempfile.mkdtemp()
os.environ["TUTOR_FAKE_AI"] = "1"

import pytest
from fastapi.testclient import TestClient

from backend import ai__client
from backend.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:  # "with" runs startup, which creates the table
        yield c


def test_documents_returns_list(client):
    r = client.get("/documents")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_ask_returns_answer_and_sources(client):
    r = client.post("/ask", json={"question": "What is this about?"})
    assert r.status_code == 200
    assert "answer" in r.json() and "sources" in r.json()


def test_upload_then_listed(client):
    r = client.post("/upload", files={"file": ("notes.pdf", b"%PDF-1.4 test", "application/pdf")})
    assert r.status_code == 200
    doc_id = r.json()["doc_id"]
    assert {"doc_id": doc_id, "filename": "notes.pdf"} in client.get("/documents").json()


def test_upload_rejects_non_pdf(client):
    r = client.post("/upload", files={"file": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 400


def test_ask_saves_to_chat_and_clear(client):
    chat_id = client.post("/chats").json()["id"]
    r = client.post("/ask", json={"question": "hi", "style": "exam", "chat_id": chat_id})
    assert r.json()["sources"][0]["file"] == "Your notes"
    chat = [c for c in client.get("/chats").json() if c["id"] == chat_id][0]
    assert [m["mine"] for m in chat["messages"]] == [True, False]
    assert client.delete(f"/chats/{chat_id}/messages").json()["messages"] == []


def test_errors_are_messages(client):
    r = client.post("/ask", json={"question": "hi", "style": "loud"})
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_import_text_and_block_local_links(client):
    assert client.post("/import", json={"type": "text", "content": "notes"}).json() == {"filename": "Pasted text"}
    r = client.post("/import", json={"type": "url", "content": "http://127.0.0.1:8000/docs"})
    assert r.status_code == 400


def test_syllabus_grade_progress(client, monkeypatch):
    units = [{"name": "Databases", "topics": ["Keys"]}]
    assert client.put("/syllabus", json=units).json() == units
    assert client.get("/syllabus").json() == units
    assert client.post("/grade", json={"topic": "Keys", "answer": "x"}).status_code == 503
    monkeypatch.setattr(ai__client, "grade_answer", lambda t, q, a: {"score": 40, "feedback": "ok"})
    assert client.post("/grade", json={"topic": "Keys", "answer": "x"}).json()["score"] == 40
    assert client.get("/progress").json() == [{"name": "Databases", "score": 40}]
    assert client.get("/today").json()["weakest"] == {"name": "Databases", "score": 40}


def test_card_review_uses_sm2(client, monkeypatch):
    monkeypatch.setattr(ai__client, "make_cards", lambda text: [{"q": "q", "a": "a"}])
    client.post("/import", json={"type": "text", "content": "notes"})
    card = client.get("/cards").json()[0]
    url = f"/cards/{card['id']}/review"
    today = date.today()
    assert client.post(url, json={"rating": "good"}).json()["due"] == str(today + timedelta(days=1))
    assert client.post(url, json={"rating": "good"}).json()["due"] == str(today + timedelta(days=6))
    assert client.post(url, json={"rating": "again"}).json()["due"] == str(today + timedelta(days=1))
