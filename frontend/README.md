# Local Tutor: Frontend

The web interface for Local Tutor, an offline AI study helper built by a team of three.

## Features

| Screen | What you can do |
|---|---|
| Log in | Create an account; every account has its own PDFs, chats and scores |
| Home | Attach PDFs, notes or links, see them all, and see today's tasks |
| Syllabus | Topics found in each PDF; open one to practise |
| Practice | Answer questions made from your PDFs, get a score and feedback |
| Chat | Ask about your PDFs, pick a tutor style, view sources and past chats |
| Progress | Scores by topic and what to revise next |
| Revision | Flashcards, and the history of everything you asked or answered |

## Tech stack

React, Vite, Tailwind CSS, Lucide icons

## Getting started

You need Node.js 22.12 or newer. From the `frontend` folder:

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

Start the backend first (see the main README). The app expects it at http://localhost:8000.
To use another address, create a file named `.env.local` in this folder and restart the app:

```
VITE_API_URL=http://localhost:8000
```

There is no sample data. If the backend or Ollama is off, the screen says so.

## Project structure

- `src/App.jsx`: menu and screen switching
- `src/api.js`: all requests to the backend
- `src/*.jsx`: one file for each screen

## Where to change things

| To change | Edit |
|---|---|
| Backend address | `VITE_API_URL` in `frontend/.env.local` (used by `vite.config.js`) |
| A request to the backend | `frontend/src/api.js` |
| Prompts for questions and grading | `ai/tutor.py` |
| How topics are found in a PDF | `ai/topics.py` |
| How much of the notes is read for an answer | `NOTES_PER_ANSWER` in `ai/rag.py` |
| Chat prompt and tutor styles | `ai/generator.py` |
| AI model | `TUTOR_MODEL` environment variable (default `llama3.2`) |
| Routes | `backend/main.py`, `backend/study.py` and `backend/auth.py` |
| Background work | `backend/worker.py` |
