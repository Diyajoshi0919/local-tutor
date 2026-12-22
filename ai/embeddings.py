
import ollama

client = ollama.Client(
    host="http://172.25.160.1:11434"
)

def generate_embedding(text):

    response = client.embeddings(
        model="nomic-embed-text",
        prompt=text
    )

    return response["embedding"]
