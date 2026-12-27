# local-tutor
Local AI Tutor using RAG


## Run everything with Docker

You need [Docker](https://docs.docker.com/get-docker/) and [Ollama](https://ollama.com/download), both running.

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
docker compose up --build
```

Open http://localhost:8080 and create an account. The first build takes a few minutes.
Stop it with `Ctrl+C`. Accounts and PDFs are kept; `docker compose down -v` deletes them.

On Linux without Docker Desktop, Ollama must also accept connections from containers:
start it with `OLLAMA_HOST=0.0.0.0`, and block port 11434 from the network with a firewall.

## Run the backend for development

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.2
ollama pull nomic-embed-text
uvicorn backend.main:app --reload
```

Then start the website (see `frontend/README.md`) and create an account.

After a PDF is attached, the backend reads it, builds the syllabus and prepares a question for
each topic in the background. Questions asked in Chat always go first.

To use a faster, less accurate model: `ollama pull llama3.2:1b`, then set `TUTOR_MODEL=llama3.2:1b`
before starting the backend. `TUTOR_THREADS` sets how many processor cores Ollama uses.

API docs: http://127.0.0.1:8000/docs. Tests: `python -m pytest`.
