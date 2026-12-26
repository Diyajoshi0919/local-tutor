
from embeddings import generate_embedding

text = "ACID properties ensure reliable database transactions."

vector = generate_embedding(text)

print("Embedding generated successfully!")
print("Number of dimensions:", len(vector))
print("First 10 values:", vector[:10])
