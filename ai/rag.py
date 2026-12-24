from ai.search import semantic_search
from ai.generator import generate_answer

def answer_question(question, top_k=3):

    # Step 1: Retrieve relevant chunks
    retrieved_chunks = semantic_search(question, top_k)

    # Step 2: Generate answer using retrieved chunks
    answer = generate_answer(question, retrieved_chunks)

    # Step 3: Collect source document and page numbers
    sources = []
    for chunk in retrieved_chunks:
        metadata = chunk.get("metadata", {})
        source = {
            "doc_id": metadata.get("doc_id"),
            "page": metadata.get("page")
        }
        if source not in sources:
            sources.append(source)

    # Step 4: Return answer and sources
    return {
        "answer": answer,
        "sources": sources
    }
