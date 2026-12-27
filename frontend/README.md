# Local Tutor: Frontend

The web interface for Local Tutor, an offline AI study helper built by a team of three.

## Features

| Screen | What you can do | Data |
|---|---|---|
| Home | Add notes and see today's tasks | PDF upload uses the backend |
| Chat | Ask questions, pick a tutor style, view sources and past chats | Uses the backend |
| Syllabus | Add units and topics, open a topic to practise | Saved in the browser |
| Practice | Answer a question, see a hint and feedback | Sample |
| Progress | See scores and what to revise next | Sample |
| Revision | Flip and rate flashcards | Sample cards, ratings saved in the browser |

## Tech stack

React, Vite, Tailwind CSS, Lucide icons

## Getting started

You need Node.js 22.12 or newer. From the `frontend` folder:

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

To connect the backend, create a file named `.env.local` in this folder and restart the app:

```
VITE_API_URL=http://localhost:8000
```

Without this file, the app uses sample replies.

## Project structure

- `src/App.jsx`: menu and screen switching
- `src/api.js`: all requests to the backend
- `src/*.jsx`: one file for each screen

## Current limitations

- AI answers are placeholders until the AI code is joined to the backend.
- Pasted text, links and answer grading are not connected yet.
- Tutor styles are sent to the backend but not used yet.