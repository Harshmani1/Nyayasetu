"""Retrieval-augmented generation: embed the query, retrieve the most
relevant chunks, and ask the local LLM to answer using only that context."""

import pickle

import numpy as np
import ollama

from backend.config import INDEX_PATH, OLLAMA_CHAT_MODEL, OLLAMA_EMBED_MODEL, TOP_K

SYSTEM_PROMPT = """You are a legal information assistant for Indian citizens. \
Answer the user's question using ONLY the CONTEXT provided below — do not use \
outside knowledge and do not invent section numbers or facts.

Rules:
- Cite the document title and section for every claim you make, e.g. (Tenant Rights, Section 2).
- If the context does not contain enough information to answer, say so clearly instead of guessing.
- Explain in simple, plain language (not legalese).
- End with a short "Suggested next steps" list when relevant.
- Always end with: "This is general information, not a substitute for advice from a licensed lawyer."
"""


class RagIndex:
    def __init__(self):
        if not INDEX_PATH.exists():
            raise FileNotFoundError(
                f"No index found at {INDEX_PATH}. Run `python ingest.py` first."
            )
        with open(INDEX_PATH, "rb") as f:
            data = pickle.load(f)
        self.vectors = data["vectors"]
        self.chunks = data["chunks"]
        norms = np.linalg.norm(self.vectors, axis=1, keepdims=True)
        self._normed = self.vectors / np.clip(norms, 1e-8, None)

    def retrieve(self, query: str, top_k: int = TOP_K):
        resp = ollama.embeddings(model=OLLAMA_EMBED_MODEL, prompt=query)
        q = np.array(resp["embedding"], dtype=np.float32)
        q = q / max(np.linalg.norm(q), 1e-8)

        scores = self._normed @ q
        top_idx = np.argsort(-scores)[:top_k]
        return [(self.chunks[i], float(scores[i])) for i in top_idx]


def answer_query(index: RagIndex, query: str, top_k: int = TOP_K):
    results = index.retrieve(query, top_k=top_k)

    context_block = "\n\n---\n\n".join(
        f"[{r['metadata']['title']} | {r['metadata']['section']}]\n{r['text']}"
        for r, _ in results
    )

    user_prompt = f"CONTEXT:\n{context_block}\n\nQUESTION: {query}"

    response = ollama.chat(
        model=OLLAMA_CHAT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )

    return response["message"]["content"], results
