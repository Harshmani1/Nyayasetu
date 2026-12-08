"""TF-IDF retrieval engine over the MongoDB document store, plus the
Ollama-based RAG engine wrapper. Both are exposed through a common
`answer(query)` -> (answer_text, sources) shape used by main.py."""

import re
from typing import Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend import database

LEGAL_DISCLAIMER = (
    "This is general information, not legal advice. It may not reflect current law "
    "or your state-specific procedure; verify with an official source or qualified lawyer."
)

_HINGLISH_TERMS = {
    r"\bchori\b|\bchuraya\b": "theft burglary stolen property police FIR",
    r"\bghar\b|\bmakan\b": "house home residential property",
    r"\bloot\b|\blut\b": "robbery theft police report",
    r"\bpolice\b|\bthana\b": "police station FIR crime report",
    r"\bfir\b": "first information report cognizable offence",
    r"\bmaar(?:pit)?\b|\bhamla\b": "assault injury police report",
    r"\bthagi\b|\bdhokha\b": "fraud cheating complaint evidence",
    r"\bkiraya\b|\bbhada\b": "rent tenancy landlord tenant deposit",
    r"\btankha\b|\bsalary\b": "wages employer unpaid salary labour",
    r"\bcyber\b|\bonline fraud\b": "cyber crime online fraud report",
}


def expand_hinglish_query(query: str) -> str:
    additions = [
        terms for pattern, terms in _HINGLISH_TERMS.items()
        if re.search(pattern, query, flags=re.IGNORECASE)
    ]
    return f"{query} {' '.join(additions)}" if additions else query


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

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 1),
            max_features=80_000,
            dtype=np.float32,
        )
        self.matrix = self.vectorizer.fit_transform(texts)
        self.metadata = metadata

    def search(self, query: str, top_k: int = 4) -> List[Dict]:
        if not query or self.vectorizer is None:
            return []

        query_vector = self.vectorizer.transform([expand_hinglish_query(query)])
        scores = cosine_similarity(query_vector, self.matrix).ravel()
        ranked_indices = np.argsort(scores)[::-1]
        results = []
        seen_documents = set()
        for idx in ranked_indices:
            score = float(scores[idx])
            if score <= 0.0:
                continue
            item = self.metadata[idx]
            document_key = (item["title"], item["source"])
            if document_key in seen_documents:
                continue
            seen_documents.add(document_key)
            results.append({**item, "score": round(score, 3)})
            if len(results) >= top_k:
                break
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
    def synthesize_answer(query: str, results: List[Dict], language: str = "english") -> str:
        if not results:
            if language == "hinglish":
                return (
                    "Is sawal ke liye local law library mein relevant source nahi mila. Main kanoon ya deadline guess nahi karunga. "
                    "Agar turant danger hai, safe jagah par jaakar 112 call karein; warna apne state/location aur thode details dein, ya official source/lawyer se verify karein.\n\n"
                    f"{LEGAL_DISCLAIMER}"
                )
            if language == "hindi":
                return (
                    "स्थानीय कानून-संग्रह में इस प्रश्न से जुड़ा स्रोत नहीं मिला। मैं कानून या समय-सीमा का अनुमान नहीं लगाऊँगा। "
                    "तत्काल खतरे में सुरक्षित स्थान पर जाएँ और 112 पर कॉल करें; अन्यथा अपना राज्य/स्थान और थोड़ा विवरण दें, या आधिकारिक स्रोत/वकील से पुष्टि करें।\n\n"
                    f"{LEGAL_DISCLAIMER}"
                )
            return (
                "I could not find a strong match in the current dataset. "
                "Try a more specific question such as 'tenant deposit refund' or 'PM-Kisan eligibility'.\n\n"
                f"{LEGAL_DISCLAIMER}"
            )

        lower_query = query.lower()
        crime_question = any(word in lower_query for word in [
            "theft", "stolen", "burglary", "robbery", "chori", "चोरी", "loot", "police", "fir",
        ])
        if crime_question:
            if language == "hinglish":
                return (
                    "Agar chor abhi aas-paas hai ya turant khatra hai, safe jagah jaakar 112 call karein; khud saamna na karein.\n\n"
                    "Abhi ye steps lein:\n"
                    "- Safe hone ke baad nearest police station mein incident report karein. FIR/complaint number aur recorded information ki copy maangein.\n"
                    "- Scene, lock ya items ko touch/clean na karein; available records ko original form mein preserve karein.\n"
                    "- Kya-kya missing hai aur incident ka approximate time note karke police ko dein.\n"
                    "- Agar police station information record na kare, Superintendent of Police ko written complaint bhejein aur delivery proof rakhein.\n\n"
                    f"{LEGAL_DISCLAIMER}"
                )
            if language == "hindi":
                return (
                    "यदि चोर अभी आसपास है या तत्काल खतरा है, सुरक्षित स्थान पर जाएँ और 112 पर कॉल करें; खुद सामना न करें।\n\n"
                    "अभी ये कदम उठाएँ:\n"
                    "- सुरक्षित होने के बाद नज़दीकी पुलिस स्टेशन में घटना की सूचना दें। FIR/शिकायत संख्या और दर्ज जानकारी की प्रति माँगें।\n"
                    "- घटनास्थल, ताले या सामान को छूने/साफ़ करने से बचें; उपलब्ध रिकॉर्ड मूल रूप में सुरक्षित रखें।\n"
                    "- क्या-क्या गायब है और घटना का अनुमानित समय लिखकर पुलिस को दें।\n"
                    "- यदि पुलिस स्टेशन सूचना दर्ज न करे, Superintendent of Police को लिखित शिकायत भेजें और भेजने का प्रमाण रखें।\n\n"
                    f"{LEGAL_DISCLAIMER}"
                )
            return (
                "If the intruder may still be nearby or anyone is in immediate danger, get to a safe place and call 112. Do not confront them.\n\n"
                "Next steps:\n"
                "- Once safe, report the incident at a police station. Ask for the FIR/complaint number and a copy of the recorded information.\n"
                "- Avoid touching or cleaning the scene, locks, or items; preserve any records in their original form.\n"
                "- Write down what is missing and the approximate time, then share it with police.\n"
                "- If a police station will not record the information, send a written complaint to the Superintendent of Police and keep proof of delivery.\n\n"
                f"{LEGAL_DISCLAIMER}"
            )
        if any(word in lower_query for word in ["deposit", "rent", "landlord", "tenant", "eviction", "kiraya", "makan"]):
            intro = (
                "This appears to be a tenancy or rental-rights issue. "
                "The most relevant passages suggest the following direction:"
            )
        elif any(word in lower_query for word in ["consumer", "refund", "fraud", "product", "service", "thagi"]):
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

        bullet_points = [f"- **{item['title']}** ({item['category']}): {item['text'][:300]}..." for item in results[:3]]
        
        return (
            f"### 📋 Summary\n"
            f"{intro}\n\n"
            f"### ⚖️ Relevant References Found\n"
            + "\n\n".join(bullet_points) + 
            f"\n\n### ⚠️ Important Notes\n"
            f"{LEGAL_DISCLAIMER}"
        )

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
