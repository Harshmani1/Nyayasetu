import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
for env_path in [
    BASE_DIR / ".env",
    BASE_DIR / "backend" / ".env",
    BASE_DIR / "database" / ".env",
]:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)

DOCS_DIR = BASE_DIR / "database" / "data" / "docs"
INDEX_PATH = BASE_DIR / "database" / "data" / "index.pkl"
_configured_mongo_uri = os.getenv(
    "MONGODB_URI",
    os.getenv("MONGO_URI", os.getenv("NAYAYSETU_DB", "")),
)
MONGO_URI = (
    _configured_mongo_uri.strip()
    if "<" not in _configured_mongo_uri and ">" not in _configured_mongo_uri
    else ""
)
MONGO_DB_NAME = os.getenv("MONGODB_DB_NAME", os.getenv("MONGO_DB_NAME", "nyayasetu"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()

OLLAMA_EMBED_MODEL = "nomic-embed-text"
OLLAMA_CHAT_MODEL = "qwen2.5:0.5b"

CHUNK_MIN_CHARS = 200
TOP_K = 4

BACKEND_URL = "http://127.0.0.1:8000"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "hindi")
SUPPORTED_LANGUAGES = ["hindi", "english", "hinglish"]
