
from ai.embeddings import client

NOT_FOUND = "Not found in your notes"

STYLES = {
    "simple": "Explain in simple words, as if to a beginner.",
    "hints": "Do not give the full answer. Give two or three hints that help the student work it out.",
    "exam": "Write an exam-style answer: a definition first, then the key points as a numbered list.",
}


def generate_answer(question, retrieved_chunks, style="simple"):

    # Check whether relevant information was retrieved
    if not retrieved_chunks:
        return NOT_FOUND

    # Combine retrieved chunks into context
    context = "\n\n".join(
        chunk["text"] for chunk in retrieved_chunks
    )

    # Construct the prompt
    prompt = f"""
    You are a helpful AI study tutor.

    Answer the student's question using ONLY the
    information provided in the context below.

    If the answer is not available in the context,
    reply with exactly: {NOT_FOUND}

    {STYLES.get(style, STYLES["simple"])}

    Context:
    {context}

    Student's Question:
    {question}

    Answer:
    """

    # Send prompt to Llama 3.2
    response = client.generate(
        model="llama3.2",
        prompt=prompt
    )

    # Return generated answer
    return response["response"]
