from ai.generator import NOT_FOUND, stream_answer
from ai.ingestion import ingest_pdf, ingest_text  # noqa: F401  (used by the backend)
from ai.search import semantic_search

# Reading notes is the slowest step: each extra piece adds about 5 seconds on a laptop.
NOTES_PER_ANSWER = 2


def is_not_found(answer):
    return NOT_FOUND.lower() in answer.lower()[:80]


def ask_stream(question, doc_ids=None, style="simple"):
    """Return (sources, pieces). The pieces arrive while the model is writing."""

    # Step 1: Retrieve relevant chunks (from these documents, or all of them)
    chunks = semantic_search(question, NOTES_PER_ANSWER, doc_ids)

    # Step 2: One source per page, with its text
    sources = {}
    for chunk in chunks:
        meta = chunk["metadata"]
        key = (meta.get("doc_id"), meta.get("page"))
        sources.setdefault(key, {"doc_id": key[0], "page": key[1], "text": chunk["text"]})

    # Step 3: Generate the answer in the chosen style
    return list(sources.values()), stream_answer(question, chunks, style)


def ask(question, doc_ids=None, style="simple"):
    sources, pieces = ask_stream(question, doc_ids, style)
    answer = "".join(pieces)
    if is_not_found(answer):
        return {"answer": NOT_FOUND, "sources": []}
    return {"answer": answer, "sources": sources}
