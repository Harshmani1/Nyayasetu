"""TF-IDF retrieval engine over the SQLite document store, plus the
Ollama-based RAG engine wrapper. Both are exposed through a common
`answer(query)` -> (answer_text, sources) shape used by main.py."""

import re
from typing import Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend import database


def chunk_text(text: str, max_chars: int = 700, overlap: int = 80) -> List[str]:
    if not text.strip():
        return []

    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: List[str] = []
    current = ""

    for paragraph in paragraphs:
        if len(current) + len(paragraph) < max_chars:
            current = f"{current}\n{paragraph}".strip()
        else:
            if current:
                chunks.append(current)
            if len(paragraph) > max_chars:
                words = paragraph.split()
                piece = ""
                for word in words:
                    if len(piece) + len(word) + 1 <= max_chars:
                        piece = f"{piece} {word}".strip()
                    else:
                        chunks.append(piece)
                        piece = word
                if piece:
                    chunks.append(piece)
                current = ""
            else:
                current = paragraph

    if current:
        chunks.append(current)

    if overlap and len(chunks) > 1:
        merged = []
        for index, chunk in enumerate(chunks):
            if index and len(chunk) < overlap:
                merged[-1] = f"{merged[-1]}\n{chunk}".strip()
            else:
                merged.append(chunk)
        return merged

    return chunks


class TfidfEngine:
    """Builds an in-memory TF-IDF index from the `documents` table.
    Call `.refresh()` after documents are added so new content is searchable."""

    def __init__(self):
        self.vectorizer = None
        self.matrix = None
        self.metadata: List[Dict] = []
        self.refresh()

    def refresh(self):
        documents = database.list_documents()
        texts, metadata = [], []
        for doc in documents:
            for chunk in chunk_text(doc["text"]):
                texts.append(f"{doc['title']}\n{doc['category']}\n{doc['source']}\n{chunk}")
                metadata.append({
                    "title": doc["title"],
                    "category": doc["category"],
                    "source": doc["source"],
                    "text": chunk,
                })

        if not texts:
            self.vectorizer, self.matrix, self.metadata = None, None, []
            return

        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform(texts)
        self.metadata = metadata

    def search(self, query: str, top_k: int = 4) -> List[Dict]:
        if not query or self.vectorizer is None:
            return []

        query_vector = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self.matrix).ravel()
        ranked_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in ranked_indices:
            score = float(scores[idx])
            if score <= 0.0:
                continue
            item = self.metadata[idx]
            results.append({**item, "score": round(score, 3)})
        return results

    @staticmethod
    def generate_followup_questions(query: str) -> List[str]:
        """Generate contextual follow-up questions like a lawyer would ask."""
        lower_query = query.lower()
        followups = []
        
        if any(word in lower_query for word in ["deposit", "rent", "landlord", "tenant", "eviction"]):
            followups = [
                "What is the amount of the disputed deposit?",
                "How long has it been since the landlord should have returned it?",
                "Do you have documentation of the deposit paid?",
                "Has the landlord provided a written explanation?",
                "What state/location is the property in?",
            ]
        elif any(word in lower_query for word in ["consumer", "refund", "fraud", "product", "service", "defective"]):
            followups = [
                "When did you purchase the product/service?",
                "Do you have the receipt or proof of purchase?",
                "Have you already contacted the seller/provider?",
                "What remedy are you seeking - replacement, refund, or repair?",
                "Is the product still under warranty?",
            ]
        elif any(word in lower_query for word in ["scheme", "benefit", "government", "yojana", "subsidy", "pension", "pm-kisan"]):
            followups = [
                "What is your annual income range?",
                "Do you own agricultural land? If yes, how much?",
                "Have you applied for this scheme before?",
                "Do you have required government documents (Aadhaar, land papers)?",
                "Which state are you from?",
            ]
        elif any(word in lower_query for word in ["complaint", "file", "legal", "notice", "petition"]):
            followups = [
                "When did the issue occur?",
                "Do you have written evidence or documentation?",
                "Have you sent a written notice to the other party?",
                "How much money is involved?",
                "Are there witnesses to the incident?",
            ]
        else:
            followups = [
                "Can you provide more specific details?",
                "When did this situation occur?",
                "Do you have any documentation?",
                "Have you already taken any action?",
                "Who are the parties involved?",
            ]
        
        return followups[:4]  # Return top 4 suggestions

    @staticmethod
    def synthesize_answer(query: str, results: List[Dict]) -> str:
        if not results:
            return (
                "I could not find a strong match in the current dataset. "
                "Try a more specific question such as 'tenant deposit refund' or 'PM-Kisan eligibility'."
            )

        lower_query = query.lower()
        if any(word in lower_query for word in ["deposit", "rent", "landlord", "tenant", "eviction"]):
            intro = (
                "This appears to be a tenancy or rental-rights issue. "
                "The most relevant passages suggest the following direction:"
            )
        elif any(word in lower_query for word in ["consumer", "refund", "fraud", "product", "service"]):
            intro = (
                "This sounds like a consumer-protection question. "
                "The best matches point to consumer rights and complaint mechanisms:"
            )
        elif any(word in lower_query for word in ["scheme", "benefit", "government", "yojana", "subsidy", "pension"]):
            intro = (
                "This looks like a government-scheme or public-policy query. "
                "The most relevant references are listed below:"
            )
        else:
            intro = "The retrieved material suggests the following answer:"

        bullet_points = [f"- {item['title']} ({item['category']}): {item['text']}" for item in results[:3]]
        return f"{intro}\n\n" + "\n\n".join(bullet_points)

    def answer(self, query: str, top_k: int = 4):
        results = self.search(query, top_k=top_k)
        return self.synthesize_answer(query, results), results


def get_ollama_engine():
    """Lazily imports rag.py so a missing `ollama` package doesn't break TF-IDF mode."""
    from rag import RagIndex, answer_query

    index = RagIndex()

    def answer(query: str, top_k: int = 4):
        text, results = answer_query(index, query, top_k=top_k)
        sources = [
            {
                "title": chunk["metadata"]["title"],
                "section": chunk["metadata"]["section"],
                "source": chunk["metadata"]["source"],
                "score": round(score, 3),
            }
            for chunk, score in results
        ]
        return text, sources

    return answer
