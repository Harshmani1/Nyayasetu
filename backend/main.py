"""FastAPI backend for LexRAG. Run with:
    uvicorn backend.main:app --reload
"""

from typing import List, Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend import database
from backend.retrieval import TfidfEngine, get_ollama_engine

app = FastAPI(title="LexRAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_tfidf_engine: Optional[TfidfEngine] = None
_ollama_answer_fn = None


@app.on_event("startup")
def startup():
    database.init_db()
    global _tfidf_engine
    _tfidf_engine = TfidfEngine()


class DocumentIn(BaseModel):
    title: str
    category: str = "Uploaded document"
    source: str = "User upload"
    text: str


class DocumentOut(DocumentIn):
    id: str


class QueryIn(BaseModel):
    query: str
    engine: Literal["tfidf", "ollama"] = "tfidf"
    top_k: int = 4


class Source(BaseModel):
    title: str
    category: Optional[str] = None
    section: Optional[str] = None
    source: str
    score: float


class QueryOut(BaseModel):
    answer: str
    sources: List[Source]
    followup_questions: List[str] = []


class HistoryItem(BaseModel):
    id: str
    timestamp: str
    engine: str
    query: str
    answer: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/documents", response_model=List[DocumentOut])
def get_documents():
    return database.list_documents()


@app.post("/documents", response_model=DocumentOut)
def create_document(doc: DocumentIn):
    doc_id = database.add_document(doc.title, doc.category, doc.source, doc.text)
    _tfidf_engine.refresh()
    return {**doc.model_dump(), "id": doc_id}


@app.post("/query", response_model=QueryOut)
def query(payload: QueryIn):
    if not payload.query.strip():
        raise HTTPException(status_code=400, detail="query must not be empty")

    if payload.engine == "tfidf":
        answer_text, results = _tfidf_engine.answer(payload.query, top_k=payload.top_k)
        sources = [
            {"title": r["title"], "category": r["category"], "source": r["source"], "score": r["score"]}
            for r in results
        ]
        followup_questions = _tfidf_engine.generate_followup_questions(payload.query)
    else:
        global _ollama_answer_fn
        try:
            if _ollama_answer_fn is None:
                _ollama_answer_fn = get_ollama_engine()
            answer_text, sources = _ollama_answer_fn(payload.query, top_k=payload.top_k)
        except FileNotFoundError as e:
            raise HTTPException(status_code=503, detail=f"Ollama index not built: {e}")
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"Ollama unavailable: {e}")
        followup_questions = _tfidf_engine.generate_followup_questions(payload.query)

    database.log_query(payload.engine, payload.query, answer_text)
    return {"answer": answer_text, "sources": sources, "followup_questions": followup_questions}


@app.get("/history", response_model=List[HistoryItem])
def history(limit: int = 20):
    return database.get_history(limit=limit)
