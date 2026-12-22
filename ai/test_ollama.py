
import ollama

client = ollama.Client(
    host="http://172.25.160.1:11434"
)

response = client.chat(
    model="llama3.2",
    messages=[
        {
            "role": "user",
            "content": "Explain RAG in two lines."
        }
    ]
)

print(response["message"]["content"])
