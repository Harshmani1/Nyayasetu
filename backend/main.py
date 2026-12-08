"""FastAPI backend for LexRAG. Run with:
    uvicorn backend.main:app --reload
"""

import os
import hashlib
import hmac
import re
import secrets
import sqlite3

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from pymongo.errors import DuplicateKeyError
from pydantic import BaseModel, Field
import ollama

from backend import database
from backend.config import (
    DEFAULT_LANGUAGE,
    ADMIN_EMAIL,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    MONGO_URI,
    OLLAMA_CHAT_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from backend.india_code import search_india_code
from backend.retrieval import LEGAL_DISCLAIMER, TfidfEngine

app = FastAPI(title="LexRAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_tfidf_engine: Optional[TfidfEngine] = None
_PASSWORD_ITERATIONS = 310_000
_SESSION_DAYS = 30


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${_PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, expected_hex = password_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(actual.hex(), expected_hex)
    except (ValueError, TypeError):
        return False


def get_current_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, str]:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Sign in to access your workspace", headers={"WWW-Authenticate": "Bearer"})
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    user = database.get_session_user(token_hash)
    if user is None:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.", headers={"WWW-Authenticate": "Bearer"})
    return {**user, "_token_hash": token_hash}


def get_optional_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, str]:
    if not authorization:
        return {"id": "guest_user", "email": "guest@nyayasetu.local", "full_name": "Guest Citizen", "role": "user"}
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token or token == "guest_token":
        return {"id": "guest_user", "email": "guest@nyayasetu.local", "full_name": "Guest Citizen", "role": "user"}
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    user = database.get_session_user(token_hash)
    if user is None:
        return {"id": "guest_user", "email": "guest@nyayasetu.local", "full_name": "Guest Citizen", "role": "user"}
    return {**user, "_token_hash": token_hash}


def get_admin_user(user: Dict[str, str] = Depends(get_current_user)) -> Dict[str, str]:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user


def issue_session(user: Dict[str, str]) -> Dict[str, str]:
    token = secrets.token_urlsafe(48)
    expires_at = (datetime.now(timezone.utc) + timedelta(days=_SESSION_DAYS)).isoformat()
    database.create_session(user["id"], hashlib.sha256(token.encode("utf-8")).hexdigest(), expires_at)
    profile = database.get_user(user["id"])
    return {"token": token, "expires_at": expires_at, "user": profile}


def resolve_engine(engine: str, gemini_api_key: str, openai_api_key: str = "") -> str:
    if engine != "auto":
        return engine
    if gemini_api_key:
        return "gemini"
    return "openai" if openai_api_key else "ollama"


def build_prompt_for_language(language: str, has_sources: bool = True) -> str:
    language_name = language.strip().lower()
    if language_name == "hinglish":
        response_language = "Hinglish (Hindi aur English ka natural, casual mix)"
        style_note = "Bilkul aise baat karo jaise ek dost lawyer samjha raha ho — warm, simple, practical. Sarkari ya mushkil bhasha bilkul mat use karo."
    elif language_name == "hindi":
        response_language = "सरल हिंदी"
        style_note = "बिल्कुल सरल हिंदी में समझाएं जैसे एक दोस्त वकील बता रहा हो — आम भाषा, practical steps।"
    else:
        response_language = "English"
        style_note = "Speak like a helpful lawyer friend — simple, warm, practical. No legal jargon."

    return f"""You are NyayaSetu — a friendly, expert Indian legal advisor conducting an ongoing, interactive legal consultation session in {response_language}.

{style_note}

YOUR GOAL: Help the user solve their problem step-by-step. If previous conversation history exists, maintain full context and build upon it directly.

CRITICAL RULES:
- PRACTICAL ADVICE FIRST, clear actionable guidance
- If previous conversation history is provided, directly answer follow-up questions without repeating basic definitions
- Translate complex Indian laws into simple human advice
- Be warm, encouraging, and solution-focused
- Write in {response_language} throughout

REQUIRED FORMAT:
**[Short summary of current question/follow-up in simple words]**

✅ **Aapko Kya Karna Chahiye:**
1. [Actionable step]
2. [Next step]

📄 **Kaanoon Kya Kehta Hai:**
[1-2 plain sentences if relevant, else skip]

⚠️ **Zaruri Baat:**
[Important warning/caveat]

💬 **Aage Aur Salah Lene Ke Liye (Continue Conversation):**
[Suggest 2-3 specific follow-up questions or next steps the user can ask next to continue this chat session]

End your response with: {LEGAL_DISCLAIMER}"""


def merge_sources(official_sources: List[dict], local_sources: List[dict], top_k: int) -> List[dict]:
    results = []
    seen = set()
    for source in [*official_sources, *local_sources]:
        key = (source.get("title", ""), source.get("section", ""), source.get("source", ""))
        if key in seen:
            continue
        seen.add(key)
        results.append(source)
        if len(results) >= top_k:
            break
    return results


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


def generate_ai_answer(
    question: str,
    sources: List[dict],
    engine: str,
    language: str,
    chat_history: Optional[List[ChatMessage]] = None
) -> str:
    source_context = "\n\n".join(
        f"[{src['title']} — {src.get('section') or src['category']}]:\n{src['text'][:400]}"
        for src in sources[:4]
    ) if sources else ""

    history_formatted = ""
    if chat_history:
        history_lines = []
        for msg in chat_history[-6:]:
            role_label = "User" if msg.role == "user" else "Advisor"
            history_lines.append(f"{role_label}: {msg.content[:400]}")
        history_formatted = "--- PREVIOUS CONVERSATION CONTEXT ---\n" + "\n".join(history_lines) + "\n-------------------------------------\n\n"

    if source_context:
        user_prompt = (
            f"{history_formatted}"
            f"Current User Question: {question}\n\n"
            f"Retrieved legal context (use only if relevant to the question above, otherwise ignore):\n{source_context}"
        )
    else:
        user_prompt = (
            f"{history_formatted}"
            f"Current User Question: {question}\n\nNote: Answer from general Indian legal knowledge."
        )

    system_prompt = build_prompt_for_language(language, has_sources=bool(sources))
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    if engine == "gemini":
        from google import genai
        from google.genai import types
        _gemini_models = [
            GEMINI_MODEL,
            "gemini-3.1-flash-lite",
            "gemini-3.1-flash-lite-preview",
            "gemini-2.5-flash-lite",
            "gemini-2.5-flash",
        ]
        answer = None
        last_error = None
        for _model in dict.fromkeys(_gemini_models):
            try:
                with genai.Client(api_key=GEMINI_API_KEY) as client:
                    response = client.models.generate_content(
                        model=_model,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            temperature=0.4,
                            max_output_tokens=1500,
                        ),
                    )
                answer = response.text
                break
            except Exception as _e:
                last_error = _e
                print(f"[NyayaSetu] Model {_model} failed: {_e}; trying next...")
                continue
        if not answer:
            raise last_error or RuntimeError("All Gemini models failed")
    elif engine == "openai":
        response = OpenAI(api_key=OPENAI_API_KEY).chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.4,
            max_tokens=1500,
        )
        answer = response.choices[0].message.content
    else:
        response = ollama.chat(model=OLLAMA_CHAT_MODEL, messages=messages)
        answer = response["message"]["content"]

    if not answer:
        raise RuntimeError("The AI provider returned an empty answer")
    if LEGAL_DISCLAIMER.lower() not in answer.lower():
        answer = f"{answer.rstrip()}\n\n{LEGAL_DISCLAIMER}"
    return answer


@app.on_event("startup")
def startup():
    database.init_db()
    global _tfidf_engine
    _tfidf_engine = TfidfEngine()


@app.on_event("shutdown")
def shutdown():
    database.close_db()


class DocumentIn(BaseModel):
    title: str
    category: str = "Uploaded document"
    source: str = "User upload"
    text: str


class DocumentOut(DocumentIn):
    id: str


class QueryIn(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    engine: Literal["auto", "tfidf", "gemini", "openai", "ollama"] = "auto"
    top_k: int = Field(default=6, ge=1, le=10)
    language: Literal["english", "hindi", "hinglish"] = DEFAULT_LANGUAGE
    chat_history: Optional[List[ChatMessage]] = Field(default_factory=list)


class Source(BaseModel):
    title: str
    category: Optional[str] = None
    section: Optional[str] = None
    source: str
    score: Optional[float] = None


class QueryOut(BaseModel):
    answer: str
    sources: List[Source]
    followup_questions: List[str] = Field(default_factory=list)
    answer_mode: str
    model_provider: Optional[str] = None
    live_search_status: str
    official_source_count: int


class HistoryItem(BaseModel):
    id: str
    timestamp: str
    engine: str
    query: str
    answer: str


class MatterIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    notes: str = Field(default="", max_length=4000)


class MatterOut(MatterIn):
    id: str
    createdAt: str


class MatterRecordIn(BaseModel):
    kind: Literal["event", "evidence", "task"]
    title: str = Field(min_length=1, max_length=180)
    detail: str = Field(default="", max_length=2000)
    date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: str = Field(default="", max_length=80)


class MatterRecordOut(MatterRecordIn):
    id: str
    matterId: str
    createdAt: str


class ReminderIn(BaseModel):
    label: str = Field(min_length=1, max_length=240)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class ReminderOut(ReminderIn):
    id: str


class SignupIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    language: Literal["english", "hindi", "hinglish"] = "hinglish"


@app.get("/health")
def health():
    return {
        "status": "ok",
        "database": "MongoDB Atlas" if MONGO_URI else "Local SQLite",
        "live_law_search": "India Code",
        "default_ai_provider": "Gemini" if GEMINI_API_KEY else "OpenAI" if OPENAI_API_KEY else "Ollama",
    }


@app.post("/auth/signup", status_code=201)
def signup(payload: SignupIn):
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    if not payload.full_name.strip():
        raise HTTPException(status_code=422, detail="Name is required")
    if database.get_user_by_email(email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    role = "admin" if ADMIN_EMAIL and email == ADMIN_EMAIL else "user"
    try:
        user = database.create_user(email, payload.full_name, hash_password(payload.password), role)
    except (DuplicateKeyError, sqlite3.IntegrityError):
        raise HTTPException(status_code=409, detail="An account with this email already exists") from None
    return issue_session(user)


@app.post("/auth/login")
def login(payload: LoginIn):
    user = database.get_user_by_email(payload.email.strip().lower())
    if user is None or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    user_id = str(user.get("id") or user.get("_id"))
    return issue_session({"id": user_id})


@app.get("/auth/me")
def current_profile(user: Dict[str, str] = Depends(get_current_user)):
    return {key: value for key, value in user.items() if not key.startswith("_")}


@app.patch("/auth/profile")
def update_profile(payload: ProfileUpdateIn, user: Dict[str, str] = Depends(get_current_user)):
    if not payload.full_name.strip():
        raise HTTPException(status_code=422, detail="Name is required")
    profile = database.update_user_profile(user["id"], payload.full_name, payload.language)
    if profile is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return profile


@app.post("/auth/logout", status_code=204)
def logout(user: Dict[str, str] = Depends(get_current_user)):
    database.revoke_session(user["_token_hash"])


@app.get("/admin/users")
def admin_users(_user: Dict[str, str] = Depends(get_admin_user)):
    return database.list_users()


@app.get("/documents", response_model=List[DocumentOut])
def get_documents(user: Dict[str, str] = Depends(get_current_user)):
    return database.list_documents(user_id=user["id"])


@app.post("/documents", response_model=DocumentOut)
def create_document(doc: DocumentIn, user: Dict[str, str] = Depends(get_current_user)):
    doc_id = database.add_document(doc.title, doc.category, doc.source, doc.text, user_id=user["id"])
    _tfidf_engine.refresh()
    return {**doc.model_dump(), "id": doc_id}


@app.get("/matters", response_model=List[MatterOut])
def get_matters(user: Dict[str, str] = Depends(get_current_user)):
    return database.list_matters(user_id=user["id"])


@app.post("/matters", response_model=MatterOut, status_code=201)
def create_matter(matter: MatterIn, user: Dict[str, str] = Depends(get_current_user)):
    return database.add_matter(matter.title.strip(), matter.notes.strip(), user_id=user["id"])


@app.delete("/matters/{matter_id}")
def remove_matter(matter_id: str, user: Dict[str, str] = Depends(get_current_user)):
    if not database.delete_matter(matter_id, user_id=user["id"]):
        raise HTTPException(status_code=404, detail="Matter not found")
    return {"deleted": True}


@app.get("/matters/{matter_id}/records", response_model=List[MatterRecordOut])
def get_matter_records(matter_id: str, user: Dict[str, str] = Depends(get_current_user)):
    if database.get_matter(matter_id, user_id=user["id"]) is None:
        raise HTTPException(status_code=404, detail="Matter not found")
    return database.list_matter_records(matter_id, user_id=user["id"])


@app.post("/matters/{matter_id}/records", response_model=MatterRecordOut, status_code=201)
def create_matter_record(matter_id: str, record: MatterRecordIn, user: Dict[str, str] = Depends(get_current_user)):
    if database.get_matter(matter_id, user_id=user["id"]) is None:
        raise HTTPException(status_code=404, detail="Matter not found")
    return database.add_matter_record(
        matter_id,
        record.kind,
        record.title.strip(),
        record.detail.strip(),
        record.date,
        record.status.strip(),
        user_id=user["id"],
    )


@app.delete("/matters/{matter_id}/records/{record_id}")
def remove_matter_record(matter_id: str, record_id: str, user: Dict[str, str] = Depends(get_current_user)):
    if database.get_matter(matter_id, user_id=user["id"]) is None:
        raise HTTPException(status_code=404, detail="Matter not found")
    if not database.delete_matter_record(matter_id, record_id, user_id=user["id"]):
        raise HTTPException(status_code=404, detail="Matter record not found")
    return {"deleted": True}


@app.get("/reminders", response_model=List[ReminderOut])
def get_reminders(user: Dict[str, str] = Depends(get_current_user)):
    return database.list_reminders(user_id=user["id"])


@app.post("/reminders", response_model=ReminderOut, status_code=201)
def create_reminder(reminder: ReminderIn, user: Dict[str, str] = Depends(get_current_user)):
    return database.add_reminder(reminder.label.strip(), reminder.date, user_id=user["id"])


@app.delete("/reminders/{reminder_id}")
def remove_reminder(reminder_id: str, user: Dict[str, str] = Depends(get_current_user)):
    if not database.delete_reminder(reminder_id, user_id=user["id"]):
        raise HTTPException(status_code=404, detail="Reminder not found")
    return {"deleted": True}


@app.post("/query", response_model=QueryOut)
def query(payload: QueryIn, user: Dict[str, str] = Depends(get_optional_user)):
    if not payload.query.strip():
        raise HTTPException(status_code=400, detail="query must not be empty")

    live_search_status = "available"
    try:
        official_sources = search_india_code(payload.query, top_k=payload.top_k)
    except Exception:
        official_sources = []
        live_search_status = "unavailable; using downloaded local sources only"

    local_results = _tfidf_engine.search(payload.query, top_k=payload.top_k)
    sources = merge_sources(official_sources, local_results, payload.top_k)
    followup_questions = _tfidf_engine.generate_followup_questions(payload.query)
    selected_engine = resolve_engine(payload.engine, GEMINI_API_KEY, OPENAI_API_KEY)
    provider_names = {"gemini": "Gemini", "openai": "OpenAI", "ollama": "Ollama"}
    provider = provider_names.get(selected_engine)
    provider_configured = (
        selected_engine == "gemini" and bool(GEMINI_API_KEY)
        or selected_engine == "openai" and bool(OPENAI_API_KEY)
        or selected_engine == "ollama"
    )

    if provider_configured:
        try:
            answer_text = generate_ai_answer(payload.query, sources, selected_engine, payload.language, chat_history=payload.chat_history)
            answer_mode = (
                f"{provider}-generated, source-grounded explanation"
                if sources else f"{provider}-generated general response (no source retrieved)"
            )
        except Exception as error:
            print(f"{provider} generation failed; using local retrieval: {error}")
            answer_text = _tfidf_engine.synthesize_answer(payload.query, sources, payload.language)
            answer_mode = "Retrieved-source fallback" if sources else "No matching source · safe local guidance"
            provider = f"{provider} unavailable · local fallback"
    else:
        answer_text = _tfidf_engine.synthesize_answer(payload.query, sources, payload.language)
        answer_mode = "Retrieved-source guidance · AI unavailable" if sources else "No matching source · local guidance"
        provider = None

    database.log_query(payload.engine, payload.query, answer_text, user_id=user["id"])
    return {
        "answer": answer_text,
        "sources": sources,
        "followup_questions": followup_questions,
        "answer_mode": answer_mode,
        "model_provider": provider,
        "live_search_status": live_search_status,
        "official_source_count": len(official_sources),
    }


@app.get("/history", response_model=List[HistoryItem])
def history(limit: int = 20, user: Dict[str, str] = Depends(get_current_user)):
    return database.get_history(limit=limit, user_id=user["id"])
