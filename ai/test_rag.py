from ai.rag import ask

question = "Why were synthetic overlapping images created?"

result = ask(question)

print("\nQuestion:", question)

print("\nAnswer:")
print(result["answer"])

print("\nSources:")

for source in result["sources"]:
    print(f"Document: {source['doc_id']}, Page: {source['page']}")