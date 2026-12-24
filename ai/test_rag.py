from ai.rag import answer_question

question = "Why were synthetic overlapping images created?"

result = answer_question(question)

print("\nQuestion:", question)

print("\nAnswer:")
print(result["answer"])

print("\nSources:")

for source in result["sources"]:
    print(f"Document: {source['doc_id']}, Page: {source['page']}")