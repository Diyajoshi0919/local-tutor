
from embeddings import generate_embedding
from vector_db import store_chunk, collection

text = "ACID properties ensure reliable database transactions."

vector = generate_embedding(text)

store_chunk(
    chunk=text,
    embedding=vector,
    doc_id="test_pdf",
    page=1
)

print("Stored successfully!")
print("Total records:", collection.count())
