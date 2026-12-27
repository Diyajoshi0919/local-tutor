
import time
from pathlib import Path
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from ai.chunking import chunk_text
from ai.embeddings import generate_embedding
from ai.generator import is_student_waiting
from ai.vector_db import store_chunk


def _let_student_go_first():
    while is_student_waiting():
        time.sleep(0.2)


def ingest_pdf(pdf_path, doc_id=None):

    # Step 1: Read the PDF
    try:
        reader = PdfReader(pdf_path)
    except PyPdfError as error:
        raise ValueError("This PDF is damaged or locked") from error

    if doc_id is None:
        doc_id = Path(pdf_path).stem

    total_chunks = 0

    # Step 2: Process each page
    for page_number, page in enumerate(reader.pages, start=1):

        text = " ".join((page.extract_text() or "").split())

        if not text.strip():
            continue

        # Step 3: Split page text into chunks
        chunks = chunk_text(text)

        # Step 4: Generate embeddings and store chunks
        for chunk in chunks:

            _let_student_go_first()
            embedding = generate_embedding(chunk)

            store_chunk(
                chunk=chunk,
                embedding=embedding,
                doc_id=doc_id,
                page=page_number
            )

            total_chunks += 1

        print(f"Processed page {page_number}")

    print(f"\nPDF ingestion completed!")
    print(f"Total pages: {len(reader.pages)}")
    print(f"Total chunks stored: {total_chunks}")

    return total_chunks


def ingest_text(text, doc_id):
    """Store pasted text or a web page. It counts as page 1."""
    total = 0
    for chunk in chunk_text(text.strip()):
        _let_student_go_first()
        store_chunk(chunk=chunk, embedding=generate_embedding(chunk), doc_id=doc_id, page=1)
        total += 1
    return total
