from ai.embeddings import generate_embedding
from ai.vector_db import collection


def semantic_search(question, top_k=3):

    # Step 1: Convert the user's question into an embedding
    question_embedding = generate_embedding(question)

    # Step 2: Search ChromaDB for similar vectors
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )

    # Step 3: Prepare the retrieved results
    retrieved_chunks = []

    for i in range(len(results["documents"][0])):

        retrieved_chunks.append({
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        })

    return retrieved_chunks