
from chunking import chunk_text

text = """
RAG stands for Retrieval Augmented Generation.
It helps Large Language Models answer questions
using external documents. First, documents are
divided into chunks. Then embeddings are created.
These embeddings are stored in a vector database.
When a user asks a question, relevant chunks are
retrieved and passed to the language model.
""" * 30

chunks = chunk_text(text)

print("Total characters:", len(text))
print("Total chunks:", len(chunks))

for i, chunk in enumerate(chunks):
    print(f"\nChunk {i+1}:")
    print(chunk[:100])
