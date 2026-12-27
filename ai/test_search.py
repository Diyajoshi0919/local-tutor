from ai.search import semantic_search

question = "What is the main topic of this document?"

results = semantic_search(question, top_k=3)

print("\nQuestion:", question)
print("\nRetrieved chunks:\n")

for i, result in enumerate(results, start=1):
    print(f"Result {i}")
    print("Text:", result["text"])
    print("Page:", result["metadata"]["page"])
    print("Distance:", result["distance"])
    print("-" * 50)