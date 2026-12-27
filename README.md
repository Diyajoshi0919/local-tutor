# Local Tutor

[![tests](https://github.com/Diyajoshi0919/local-tutor/actions/workflows/tests.yml/badge.svg)](https://github.com/Diyajoshi0919/local-tutor/actions/workflows/tests.yml)

An AI study tutor that turns your PDFs into a syllabus, practice questions and flashcards, and answers questions from them with page references. The AI runs on your own computer with [Ollama](https://ollama.com), so your notes never leave it.

![Chat explaining deadlocks from an attached PDF, with page references](docs/screenshots/chat.png)

## Features

- **Ask your notes:** answers come only from your PDFs, with the page they came from. Pick a style: simple, hints only, or exam.
- **Automatic syllabus:** topics are read from the PDF's bookmarks and headings. The AI is asked only when there are none.
- **Practice:** a question for each topic, with a hint, a score, feedback and the correct answer.
- **Revision:** flashcards scheduled with the SM-2 spaced repetition method, and a history of everything you asked or answered.
- **Progress:** average score for each topic, and what to revise next.
- **Accounts:** each student has their own PDFs, chats and scores.
- **More than PDFs:** paste text or a link to a web page.

## Screenshots

| Home | Syllabus made from a PDF |
|---|---|
| ![Home screen with an attached PDF and today's tasks](docs/screenshots/home.png) | ![Topics found in an operating systems PDF](docs/screenshots/syllabus.png) |

| Practice | Revision |
|---|---|
| ![Practice question from the PDF with an answer box](docs/screenshots/practice.png) | ![Flashcard with its revision schedule](docs/screenshots/revision.png) |

## Quick start with Docker

You need [Docker](https://docs.docker.com/get-docker/) and [Ollama](https://ollama.com/download), both running.

```bash
git clone https://github.com/Diyajoshi0919/local-tutor.git
cd local-tutor
ollama pull llama3.2
ollama pull nomic-embed-text
docker compose up --build
```

Open http://localhost:8080 and create an account. The first build takes a few minutes.

`Ctrl+C` stops it and keeps your data. `docker compose down -v` also deletes all accounts and PDFs.

> **Linux without Docker Desktop:** Ollama must accept connections from containers. Start it with `OLLAMA_HOST=0.0.0.0`, and block port 11434 from the network with a firewall.

## How it works

```mermaid
flowchart LR
    A[PDF, text or link] --> B[Find topics<br/>from headings]
    A --> C[Split into chunks]
    C --> D[Embeddings<br/>nomic-embed-text]
    D --> E[(ChromaDB)]
    B --> F[Syllabus]
    F --> G[Practice questions<br/>and flashcards]
    E --> G
    Q[Your question] --> H[Find the 2 closest chunks]
    E --> H
    H --> I[llama3.2 writes<br/>the answer]
    I --> J[Answer with<br/>page references]
```

This is retrieval-augmented generation (RAG): the model is given the most relevant parts of your notes and told to answer only from them.

**Making it usable without a graphics card.** On an 8-core laptop, reading the prompt takes longer than writing the answer. So the app:

- sends only the two most relevant chunks, with duplicates removed
- shows the answer word by word while it is written
- prepares practice questions in the background, and holds that work while a student is chatting

With this, answers start in about 10 seconds on our test laptop (8-core ARM, no GPU). Before, they took about a minute.

## Tech stack

| Part | Built with |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS |
| Backend | FastAPI, SQLModel, SQLite |
| AI | Ollama (`llama3.2`, `nomic-embed-text`), ChromaDB, pypdf |
| Running and testing | Docker, pytest, GitHub Actions |

## Development setup

You need Python 3.12, Node.js 22.12 or newer, and Ollama with both models (see above).

**Backend**, from the project folder:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

**Frontend**, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The API docs are at http://localhost:8000/docs.

**Tests** use fake AI answers, so they do not need Ollama:

```bash
python -m pytest
```

## Settings

All are optional environment variables, set before starting the backend.

| Variable | What it does | Default |
|---|---|---|
| `TUTOR_MODEL` | Ollama model that writes answers. `llama3.2:1b` is smaller and faster, but less accurate. | `llama3.2` |
| `TUTOR_THREADS` | Processor cores Ollama uses | all on ARM, Ollama's choice elsewhere |
| `TUTOR_DATA_DIR` | Folder for the database and PDFs | `backend/` |
| `OLLAMA_HOST` | Address of Ollama | `http://127.0.0.1:11434` |
| `TUTOR_FAKE_AI=1` | Fake answers, to work on screens without Ollama | off |

`docker-compose.yml` passes on `TUTOR_MODEL` and sets the data folder and Ollama address itself.

## Project structure

```
ai/                  RAG pipeline, topic finding, questions and grading
backend/
  main.py            uploads, chat and history
  study.py           syllabus, practice, progress and flashcards
  auth.py            accounts and login
  worker.py          background work: reads PDFs, prepares questions
  website.py         serves the website and API together, for Docker
  test__api.py       tests
frontend/src/        one file for each screen; api.js has every request
```

[frontend/README.md](frontend/README.md) lists which file to edit for common changes.

## Limitations

- Scanned PDFs do not work, because their pages are images without text.
- Scores and answers come from a small model and can be wrong. Check them against your notes.
- It is made for use on your own computer. Before putting it online, it needs HTTPS, a limit on login attempts and a password reset.

## Team

| | Main area |
|---|---|
| [@Diyajoshi0919](https://github.com/Diyajoshi0919) | AI pipeline and integration |
| [@harshita485](https://github.com/harshita485) | Backend |
| [@SakshiKhakhal05](https://github.com/SakshiKhakhal05) | Frontend |
