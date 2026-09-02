import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
for env_path in [
    BASE_DIR / ".env",
    BASE_DIR / "backend" / ".env",
    BASE_DIR.parent / ".env",
]:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)

DOCS_DIR = BASE_DIR / "data" / "docs"
INDEX_PATH = BASE_DIR / "data" / "index.pkl"
SEED_JSON_PATH = BASE_DIR / "data" / "legal_documents.json"

MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB_NAME = "lexrag"

OLLAMA_EMBED_MODEL = "nomic-embed-text"
OLLAMA_CHAT_MODEL = "llama3.2"

CHUNK_MIN_CHARS = 200
TOP_K = 4

BACKEND_URL = "http://127.0.0.1:8000"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "hindi")
SUPPORTED_LANGUAGES = ["hindi", "english", "hinglish"]
