from ai.embeddings import generate_embedding
from ai.vector_db import collection


def semantic_search(question, top_k=3, doc_id=None):
    #generate embeddings for the question
    question_embedding = generate_embedding(question)
    #search in the database for the most relevant chunks
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k,
        where={"doc_id": doc_id} if doc_id else None,
        include=["documents", "metadatas", "distances"]
    )
    #retrieve the relevant chunks from the results
    retrieved_chunks = []
    for i in range(len(results["documents"][0])):
        retrieved_chunks.append({
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        })
    return retrieved_chunks