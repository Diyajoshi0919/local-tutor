from ai.generator import generate_answer
#sample retrived chunks
retrieved_chunks=[{"text": """ACID properties are a set of properties that guarantee that database transactions are processed reliably. ACID stands for Atomicity, Consistency, Isolation, and Durability. These properties ensure that database transactions are completed fully or not at all, maintain data integrity, operate independently without interference, and preserve data even in the event of a system failure."""}]
question="What are acid properties?"
answer=generate_answer(question,retrieved_chunks)
print("Answer:",answer)