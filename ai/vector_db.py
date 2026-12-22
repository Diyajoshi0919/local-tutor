
import chromadb

# Create a persistent database
client = chromadb.PersistentClient(path="chroma_db")

# Create a collection to store our PDF chunks
collection = client.get_or_create_collection(
    name="study_notes"
)

def store_chunk(chunk, embedding, doc_id, page):
    collection.add(
        ids=[f"{doc_id}_{page}_{collection.count()}"],
        documents=[chunk],
        embeddings=[embedding],
        metadatas=[{
            "doc_id": doc_id,
            "page": page
        }]
    )

print("ChromaDB initialized!")
