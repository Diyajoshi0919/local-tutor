# Local Tutor

A study app that runs on your own laptop. You upload a PDF of your notes, and it makes a syllabus, practice questions and flashcards from it. You can also ask it questions, and it tells you which page the answer came from.

It uses Ollama to run the AI model locally, so there are no API keys and your notes stay on your laptop.

![Chat](docs/screenshots/chat.png)

## What it does

- Finds the topics in your PDF and makes a syllabus
- Gives you a practice question for each topic and scores your answer
- Answers questions from your notes
- Makes flashcards and tells you when to revise them
- Shows your weakest topic
- Saves your PDFs, chats and scores in your account

| | |
|---|---|
| ![Home](docs/screenshots/home.png) | ![Syllabus](docs/screenshots/syllabus.png) |
| ![Practice](docs/screenshots/practice.png) | ![Revision](docs/screenshots/revision.png) |

## How to run it

Install [Docker](https://docs.docker.com/get-docker/) and [Ollama](https://ollama.com/download), and keep both running. Then:

```bash
git clone https://github.com/Diyajoshi0919/local-tutor.git
cd local-tutor
ollama pull llama3.2
ollama pull nomic-embed-text
docker compose up --build
```

Open http://localhost:8080 and create an account. The first build takes a few minutes.

If you use Linux without Docker Desktop, start Ollama with `OLLAMA_HOST=0.0.0.0` so that Docker can reach it. Block port 11434 in your firewall, because this also opens it to your network.

## Running without Docker

You need Python 3.12, Node 22 and Ollama with the two models above.

Backend:

```bash
python -m venv .venv
source .venv/bin/activate    # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Frontend, in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

To run the tests: `python -m pytest`

## How it works

```mermaid
flowchart TD
    A[Upload PDF] --> B[Find topics]
    A --> C[Split into pieces and save in ChromaDB]
    B --> D[Syllabus]
    D --> E[Practice questions and flashcards]
    C --> E
    Q[Ask a question] --> F[Find the closest pieces]
    C --> F
    F --> G[Llama 3.2 writes the answer]
    G --> H[Answer with page numbers]
```

1. The PDF is split into small pieces, and each piece is stored in ChromaDB as an embedding.
2. When you ask something, we find the two pieces closest to your question.
3. Those pieces and your question go to Llama 3.2, which answers using only them.

The hard part was speed. It runs without a GPU, and at first an answer took about a minute. Now it starts in about 10 seconds, because we send less text to the model, show the answer while it is being written, and pause the background work during a chat.

If it is still slow for you, try the smaller model. It is faster but makes more mistakes:

```bash
ollama pull llama3.2:1b
TUTOR_MODEL=llama3.2:1b docker compose up
```

## Built with

React, Tailwind CSS, FastAPI, SQLite, ChromaDB, Ollama and Docker

## Known issues

- Scanned PDFs don't work, only ones with real text
- The model is small, so answers and scores are sometimes wrong
- There is no password reset yet

## Team

- [Diya](https://github.com/Diyajoshi0919): AI and integration
- [Harshita](https://github.com/harshita485): backend
- [Sakshi](https://github.com/SakshiKhakhal05): frontend
