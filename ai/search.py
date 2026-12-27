from ai.embeddings import generate_embedding
from ai.vector_db import collection


def semantic_search(question, top_k=3, doc_ids=None):
    """The most relevant chunks. doc_ids limits the search to those documents."""
    #generate embeddings for the question
    question_embedding = generate_embedding(question)
    #search in the database for the most relevant chunks
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k * 3,  # extra ones, because repeated text is dropped below
        where={"doc_id": {"$in": list(doc_ids)}} if doc_ids is not None else None,
        include=["documents", "metadatas", "distances"]
    )
    #retrieve the relevant chunks from the results
    retrieved_chunks = []
    seen = set()
    for text, metadata, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        if text in seen:
            continue
        seen.add(text)
        retrieved_chunks.append({"text": text, "metadata": metadata, "distance": distance})
    return retrieved_chunks[:top_k]
