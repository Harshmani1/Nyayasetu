"""Reads reference documents, splits them into section-level chunks,
embeds each chunk via a local Ollama model, and saves the index to disk."""

import pickle
import re
import sys

import numpy as np
import ollama

from backend.config import DOCS_DIR, INDEX_PATH, OLLAMA_EMBED_MODEL

SECTION_RE = re.compile(r"\n(?=SECTION \d+:)")


def chunk_document(text: str, filename: str):
    lines = text.strip().splitlines()
    title = lines[0].replace("TITLE:", "").strip() if lines else filename
    source_line = next((l for l in lines if l.startswith("SOURCE:")), "")
    source = source_line.replace("SOURCE:", "").strip()

    body = "\n".join(lines)
    sections = [s.strip() for s in SECTION_RE.split(body) if s.strip().startswith("SECTION")]

    chunks = []
    for section in sections:
        heading = section.splitlines()[0]
        chunks.append({
            "text": f"Document: {title}\n{heading}\n\n{section}",
            "metadata": {
                "file": filename,
                "title": title,
                "source": source,
                "section": heading,
            },
        })
    return chunks


def build_index():
    if not DOCS_DIR.exists() or not any(DOCS_DIR.glob("*.txt")):
        print(f"No .txt files found in {DOCS_DIR}. Add reference documents there first.")
        sys.exit(1)

    all_chunks = []
    for path in sorted(DOCS_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        all_chunks.extend(chunk_document(text, path.name))

    print(f"Embedding {len(all_chunks)} chunks from {len(list(DOCS_DIR.glob('*.txt')))} documents...")

    vectors = []
    for i, chunk in enumerate(all_chunks):
        resp = ollama.embeddings(model=OLLAMA_EMBED_MODEL, prompt=chunk["text"])
        vectors.append(resp["embedding"])
        print(f"  [{i + 1}/{len(all_chunks)}] {chunk['metadata']['section']}")

    index = {
        "vectors": np.array(vectors, dtype=np.float32),
        "chunks": all_chunks,
    }
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(INDEX_PATH, "wb") as f:
        pickle.dump(index, f)

    print(f"Saved index with {len(all_chunks)} chunks to {INDEX_PATH}")


if __name__ == "__main__":
    build_index()
