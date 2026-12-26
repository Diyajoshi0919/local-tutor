# local-tutor
Local AI Tutor using RAG


## Run the backend

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.2
ollama pull nomic-embed-text
uvicorn backend.main:app --reload
```

API docs: http://127.0.0.1:8000/docs. Tests: `python -m pytest`.
