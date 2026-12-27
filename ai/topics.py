"""Find the topics of a document, to build the syllabus.

PDFs: bookmarks first, then headings (bigger text). Neither needs the model, so it
is quick. The model is asked only when a document has no headings (see ai/tutor.py).
"""
import re
from collections import Counter

from pypdf import PdfReader

MAX_TOPICS = 20
NUMBER = re.compile(r"^(?:chapter|unit|section|module)?\s*\d+(?:\.\d+)*\s*[.:)\-–—]?\s+", re.I)


def _clean(titles):
    """Drop numbering, page furniture and repeats."""
    result, seen = [], set()
    for title in titles:
        name = " ".join(NUMBER.sub("", title).split()).strip(" .:-–—•")[:80]
        if len(re.findall(r"[^\W\d_]", name)) < 3 or name.lower() in seen:
            continue
        seen.add(name.lower())
        result.append(name)
    return result[:MAX_TOPICS]


def _pick(titles):
    """If most headings are numbered, the others are usually not topics."""
    numbered = [t for t in titles if NUMBER.match(t)]
    return _clean(numbered if len(numbered) >= 3 else titles)


def _bookmarks(reader):
    try:
        return [item.title for item in reader.outline if not isinstance(item, list)]
    except Exception:  # some PDFs have broken bookmarks
        return []


def _lines(reader):
    """Every line of the PDF as (text size, text)."""
    lines = []
    for page in reader.pages:
        current = {"y": None, "size": 0, "text": ""}

        def visit(text, cm, tm, font, size):
            if not text.strip():
                return
            real = round(abs(size * (tm[3] or tm[0]) * (cm[3] or 1)), 1)
            y = round(tm[5] * (cm[3] or 1) + cm[5])
            if y != current["y"] or real != current["size"]:
                lines.append([real, ""])
                current.update(y=y, size=real)
            lines[-1][1] += text.replace("\n", " ")

        page.extract_text(visitor_text=visit)
    return [(size, text.strip()) for size, text in lines if text.strip()]


def pdf_topics(path):
    reader = PdfReader(path)
    topics = _pick(_bookmarks(reader))
    if len(topics) >= 3:
        return topics

    lines = _lines(reader)
    sizes = Counter()
    for size, text in lines:
        sizes[size] += len(text)
    if not sizes:
        return []
    body = sizes.most_common(1)[0][0]
    # The biggest text size that is used for at least 3 headings
    for size in sorted((s for s in sizes if s > body * 1.1), reverse=True):
        topics = _pick([text for s, text in lines if s == size and len(text) <= 100])
        if len(topics) >= 3:
            return topics
    return []


def text_topics(text):
    """Pasted notes: lines written as "# Heading" or "1. Heading"."""
    lines = [line.strip() for line in text.splitlines()]
    marked = [line.lstrip("# ") for line in lines if re.match(r"#{1,3} ", line)]
    topics = _clean(marked)
    return topics if len(topics) >= 3 else []
