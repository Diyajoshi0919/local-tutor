import os
import tempfile

# Set before importing the app: use a throwaway database and fake AI.
os.environ["TUTOR_DATA_DIR"] = tempfile.mkdtemp()
os.environ["TUTOR_FAKE_AI"] = "1"

import pytest
from fastapi.testclient import TestClient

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
