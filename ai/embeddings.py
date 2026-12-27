import ollama

# Uses Ollama on this laptop. If Ollama runs elsewhere (WSL, Docker),
# set the OLLAMA_HOST environment variable instead of editing this file.
client = ollama.Client()


def generate_embedding(text):

    response = client.embeddings(
        model="nomic-embed-text",
        prompt=text,
        keep_alive="30m"
    )

    return response["embedding"]
