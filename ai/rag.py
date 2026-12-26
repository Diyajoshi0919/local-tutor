from ai.generator import NOT_FOUND, generate_answer
from ai.ingestion import ingest_pdf, ingest_text  # noqa: F401  (used by the backend)
from ai.search import semantic_search


def ask(question, doc_id=None, style="simple", top_k=3):

    # Step 1: Retrieve relevant chunks (from one document, or all of them)
    chunks = semantic_search(question, top_k, doc_id)
    if not chunks:
        return {"answer": NOT_FOUND, "sources": []}

    # Step 2: Generate the answer in the chosen style
    answer = generate_answer(question, chunks, style)
    if NOT_FOUND.lower() in answer.lower()[:80]:
        return {"answer": NOT_FOUND, "sources": []}

    # Step 3: One source per page, with its text
    sources = {}
    for chunk in chunks:
        meta = chunk["metadata"]
        key = (meta.get("doc_id"), meta.get("page"))
        sources.setdefault(key, {"doc_id": key[0], "page": key[1], "text": chunk["text"]})

    return {"answer": answer, "sources": list(sources.values())}
