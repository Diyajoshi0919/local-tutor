
from ai.embeddings import client

def generate_answer(question, retrieved_chunks):

    # Check whether relevant information was retrieved
    if not retrieved_chunks:
        return "I could not find relevant information in your study material."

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
    clearly say that you could not find the answer
    in the provided study material.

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
