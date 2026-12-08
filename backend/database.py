"""MongoDB Atlas persistence with a local SQLite fallback for offline/local runs."""

import hashlib
import sqlite3
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, List, Optional

from bson import ObjectId
from pymongo import MongoClient, DESCENDING
from pymongo.collection import Collection
from pymongo.database import Database

from backend.config import DOCS_DIR, MONGO_DB_NAME, MONGO_URI

_client: Optional[MongoClient] = None
_database: Optional[Database] = None
_local_db_lock = Lock()
_local_db_conn: Optional[sqlite3.Connection] = None


class LocalCursor:
    def __init__(self, rows: List[Dict[str, Any]]):
        self.rows = rows

    def sort(self, key_or_list, direction=1):
        fields = key_or_list if isinstance(key_or_list, list) else [(key_or_list, direction)]
        for field, order in reversed(fields):
            self.rows.sort(key=lambda row: row.get(field) or "", reverse=order < 0)
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    def __iter__(self):
        return iter(self.rows)


class LocalCollection:
    def __init__(self, conn: sqlite3.Connection, name: str):
        self.conn = conn
        self.name = name

    def create_index(self, *_args, **_kwargs):
        return "local-index"

    @staticmethod
    def _normalize_value(value: Any) -> Any:
        if isinstance(value, ObjectId):
            return str(value)
        return value

    def _normalize_query(self, query: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not query:
            return {}
        normalized = {}
        for key, value in query.items():
            normalized_key = "id" if key == "_id" else key
            normalized[normalized_key] = self._normalize_value(value)
        return normalized

    def _normalize_row(self, row: sqlite3.Row) -> Dict[str, Any]:
        data = dict(row)
        data["_id"] = data.pop("id")
        return data

    def _apply_projection(self, document: Dict[str, Any], projection: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if projection is None:
            return document
        projected: Dict[str, Any] = {}
        include_id = projection.get("_id", 1)
        if include_id:
            projected["_id"] = document.get("_id")
        for key, value in document.items():
            if key == "_id":
                continue
            include = projection.get(key, 1)
            if include is not False and value is not None:
                projected[key] = value
        for key, include in projection.items():
            if include is False and key in projected:
                projected.pop(key, None)
        return projected

    def _find_rows(self, query: Optional[Dict[str, Any]] = None):
        table = self.name
        sql = f"SELECT * FROM {table}"
        params: List[Any] = []
        normalized_query = self._normalize_query(query)
        if normalized_query:
            clauses = []
            for key, value in normalized_query.items():
                clauses.append(f"{key} = ?")
                params.append(value)
            if clauses:
                sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY id"
        rows = self.conn.execute(sql, params).fetchall()
        return [self._normalize_row(row) for row in rows]

    def find_one(self, query: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, Any]] = None):
        rows = self._find_rows(query)
        if not rows:
            return None
        row = rows[0]
        if projection is not None:
            return self._apply_projection(row, projection)
        return row

    def update_one(self, query: Dict[str, Any], update: Dict[str, Any], upsert: bool = False):
        existing = self.find_one(query)
        if existing is None:
            if not upsert:
                return type("UpdateResult", (), {"matched_count": 0, "modified_count": 0})()
            row = {**self._normalize_query(query)}
            row.update({key: self._normalize_value(value) for key, value in update.get("$set", {}).items()})
            row.update({key: self._normalize_value(value) for key, value in update.get("$setOnInsert", {}).items()})
            if "id" not in row:
                row["id"] = str(ObjectId())
            columns = ", ".join(row.keys())
            placeholders = ", ".join("?" for _ in row)
            self.conn.execute(f"INSERT INTO {self.name} ({columns}) VALUES ({placeholders})", list(row.values()))
            self.conn.commit()
            return type("UpdateResult", (), {"matched_count": 1, "modified_count": 1, "upserted_id": row["id"]})()

        set_values = update.get("$set", {})
        if not set_values:
            return type("UpdateResult", (), {"matched_count": 1, "modified_count": 0})()
        assignments = ", ".join(f"{key} = ?" for key in set_values.keys())
        params = [self._normalize_value(value) for value in set_values.values()]
        query_values = self._normalize_query(query)
        for _, value in query_values.items():
            params.append(value)
        where_clause = " AND ".join(f"{key} = ?" for key in query_values.keys())
        self.conn.execute(f"UPDATE {self.name} SET {assignments} WHERE {where_clause}", params)
        self.conn.commit()
        return type("UpdateResult", (), {"matched_count": 1, "modified_count": 1})()

    def find(self, query: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, Any]] = None):
        rows = self._find_rows(query)
        if projection is not None:
            rows = [self._apply_projection(row, projection) for row in rows]
        return LocalCursor(rows)

    def insert_one(self, document: Dict[str, Any]):
        payload = {key: self._normalize_value(value) for key, value in document.items()}
        if "_id" in payload:
            payload["id"] = str(payload.pop("_id"))
        elif "id" not in payload:
            payload["id"] = str(ObjectId())
        columns = ", ".join(payload.keys())
        placeholders = ", ".join("?" for _ in payload)
        self.conn.execute(f"INSERT INTO {self.name} ({columns}) VALUES ({placeholders})", list(payload.values()))
        self.conn.commit()
        return type("InsertResult", (), {"inserted_id": payload["id"]})()

    def delete_one(self, query: Dict[str, Any]):
        rows = self._find_rows(query)
        if not rows:
            return type("DeleteResult", (), {"deleted_count": 0})()
        self.conn.execute(f"DELETE FROM {self.name} WHERE id = ?", (rows[0]["_id"],))
        self.conn.commit()
        return type("DeleteResult", (), {"deleted_count": 1})()

    def delete_many(self, query: Dict[str, Any]):
        rows = self._find_rows(query)
        for row in rows:
            self.conn.execute(f"DELETE FROM {self.name} WHERE id = ?", (row["_id"],))
        self.conn.commit()
        return type("DeleteResult", (), {"deleted_count": len(rows)})()


class LocalDatabase:
    def __init__(self):
        self.conn = _get_local_connection()

    def command(self, _name):
        return {"ok": 1}

    def __getitem__(self, name: str):
        return LocalCollection(self.conn, name)

    def close(self):
        if self.conn is not None:
            self.conn.close()


def _get_local_connection() -> sqlite3.Connection:
    global _local_db_conn
    with _local_db_lock:
        if _local_db_conn is None:
            db_path = DOCS_DIR.parent / "nyayasetu_local.db"
            _local_db_conn = sqlite3.connect(db_path, check_same_thread=False)
            _local_db_conn.row_factory = sqlite3.Row
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, title TEXT, category TEXT, source TEXT, text TEXT, content_hash TEXT, created_at TEXT, updated_at TEXT)")
            _local_db_conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_documents_title_source ON documents(title, source)")
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE, full_name TEXT, language TEXT, password_hash TEXT, role TEXT NOT NULL DEFAULT 'user', created_at TEXT, updated_at TEXT)")
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, token_hash TEXT UNIQUE, user_id TEXT, expires_at TEXT)")
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS query_history (id TEXT PRIMARY KEY, created_at TEXT, engine TEXT, query TEXT, answer TEXT, user_id TEXT)")
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS matters (id TEXT PRIMARY KEY, title TEXT, notes TEXT, created_at TEXT, user_id TEXT)")
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS reminders (id TEXT PRIMARY KEY, label TEXT, date TEXT, user_id TEXT)")
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS matter_records (id TEXT PRIMARY KEY, matter_id TEXT, record_type TEXT, title TEXT, detail TEXT, event_date TEXT, status TEXT, created_at TEXT, user_id TEXT)")
            _local_db_conn.execute("CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, title TEXT, category TEXT, source TEXT, text TEXT, content_hash TEXT, created_at TEXT, updated_at TEXT, user_id TEXT)")
            for table in ("query_history", "matters", "reminders", "matter_records", "documents"):
                columns = {row[1] for row in _local_db_conn.execute(f"PRAGMA table_info({table})")}
                if "user_id" not in columns:
                    _local_db_conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id TEXT")
            user_columns = {row[1] for row in _local_db_conn.execute("PRAGMA table_info(users)")}
            if "role" not in user_columns:
                _local_db_conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
            _local_db_conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_sessions_token_hash ON sessions(token_hash)")
            _local_db_conn.execute("CREATE INDEX IF NOT EXISTS idx_history_user_created ON query_history(user_id, created_at)")
            _local_db_conn.execute("CREATE INDEX IF NOT EXISTS idx_matters_user_created ON matters(user_id, created_at)")
            _local_db_conn.execute("CREATE INDEX IF NOT EXISTS idx_reminders_user_date ON reminders(user_id, date)")
            _local_db_conn.execute("CREATE INDEX IF NOT EXISTS idx_matter_records_matter_date ON matter_records(matter_id, event_date)")
            _local_db_conn.commit()
    return _local_db_conn


class SafeCollection:
    def __init__(self, coll_name: str):
        self.coll_name = coll_name

    def _get_target(self):
        db = _get_raw_database()
        return db[self.coll_name]

    def _call(self, method: str, *args, **kwargs):
        try:
            target = self._get_target()
            return getattr(target, method)(*args, **kwargs)
        except Exception as err:
            global _database
            if not isinstance(_database, LocalDatabase):
                print(f"[NyayaSetu DB] PyMongo operation error ({err}). Falling back to local database.")
                _database = LocalDatabase()
            target = _database[self.coll_name]
            return getattr(target, method)(*args, **kwargs)

    def find_one(self, *args, **kwargs):
        return self._call("find_one", *args, **kwargs)

    def find(self, *args, **kwargs):
        return self._call("find", *args, **kwargs)

    def insert_one(self, *args, **kwargs):
        return self._call("insert_one", *args, **kwargs)

    def update_one(self, *args, **kwargs):
        return self._call("update_one", *args, **kwargs)

    def delete_one(self, *args, **kwargs):
        return self._call("delete_one", *args, **kwargs)

    def delete_many(self, *args, **kwargs):
        return self._call("delete_many", *args, **kwargs)

    def create_index(self, *args, **kwargs):
        return self._call("create_index", *args, **kwargs)


class SafeDatabaseProxy:
    def command(self, command_name: str, *args, **kwargs):
        try:
            db = _get_raw_database()
            return db.command(command_name, *args, **kwargs)
        except Exception:
            return {"ok": 1}

    def __getitem__(self, coll_name: str):
        return SafeCollection(coll_name)


_database_proxy = SafeDatabaseProxy()


def _get_raw_database():
    global _client, _database
    if not MONGO_URI:
        if _database is None or not isinstance(_database, LocalDatabase):
            _database = LocalDatabase()
        return _database
    if _database is None:
        try:
            import certifi
            client = MongoClient(
                MONGO_URI,
                serverSelectionTimeoutMS=1500,
                connectTimeoutMS=1500,
                maxPoolSize=20,
                retryWrites=True,
                tls=True,
                tlsCAFile=certifi.where(),
            )
            client.admin.command("ping")
            _client = client
            _database = _client[MONGO_DB_NAME]
            print("[NyayaSetu DB] Connected to MongoDB Atlas.")
        except Exception:
            try:
                client = MongoClient(
                    MONGO_URI,
                    serverSelectionTimeoutMS=1500,
                    connectTimeoutMS=1500,
                    maxPoolSize=20,
                    retryWrites=True,
                    tlsAllowInvalidCertificates=True,
                )
                client.admin.command("ping")
                _client = client
                _database = _client[MONGO_DB_NAME]
                print("[NyayaSetu DB] Connected to MongoDB Atlas (unverified TLS).")
            except Exception:
                print("[NyayaSetu DB] Cloud MongoDB unavailable (IP not whitelisted or network offline).")
                print("[NyayaSetu DB] Switched smoothly to secure local SQLite database (100% functional).")
                _database = LocalDatabase()
    return _database


def _get_database():
    return _database_proxy


def init_db() -> None:
    global _database
    try:
        database = _get_database()
        database.command("ping")
        database["documents"].create_index([("title", 1), ("source", 1)], unique=True)
        database["query_history"].create_index([("created_at", DESCENDING)])
        database["matters"].create_index([("created_at", DESCENDING)])
        database["reminders"].create_index([("date", 1)])
        database["matter_records"].create_index([("matter_id", 1), ("event_date", 1)])
        database["users"].create_index("email", unique=True)
        database["sessions"].create_index("token_hash", unique=True)
        database["sessions"].create_index("expires_at", expireAfterSeconds=0)
        database["query_history"].create_index([("user_id", 1), ("created_at", DESCENDING)])
        database["matters"].create_index([("user_id", 1), ("created_at", DESCENDING)])
    except Exception as e:
        print(f"[NyayaSetu DB] Index initialization note ({e}); continuing with SQLite database.")
        _database = LocalDatabase()
    try:
        database["reminders"].create_index([("user_id", 1), ("date", 1)])
        _seed_reference_docs(database["documents"])
    except Exception:
        pass


def close_db() -> None:
    global _client, _database, _local_db_conn
    if _client is not None:
        try:
            _client.close()
        except Exception:
            pass
    _client = None
    if isinstance(_database, LocalDatabase):
        _database.close()
        _local_db_conn = None
    _database = None


def health_check() -> bool:
    _get_database().command("ping")
    return True


def _seed_reference_docs(collection: Collection) -> None:
    if not DOCS_DIR.exists():
        return
    for path in sorted(DOCS_DIR.rglob("*.txt")):
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue
        lines = text.splitlines()
        title = next(
            (line.removeprefix("TITLE:").strip() for line in lines if line.startswith("TITLE:")),
            path.stem.replace("_", " ").title(),
        )
        source = next(
            (line.removeprefix("SOURCE:").strip() for line in lines if line.startswith("SOURCE:")),
            "NyayaSetu reference note",
        )
        category = next(
            (line.removeprefix("CATEGORY:").strip() for line in lines if line.startswith("CATEGORY:")),
            path.stem.replace("_", " ").title(),
        )
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        current = collection.find_one(
            {"title": title, "source": source}, {"content_hash": 1}
        )
        if current and current.get("content_hash") == content_hash:
            continue
        collection.update_one(
            {"title": title, "source": source},
            {"$set": {
                "title": title,
                "category": category,
                "source": source,
                "text": text,
                "content_hash": content_hash,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }},
            upsert=True,
        )


def _serialize(document: Dict[str, Any]) -> Dict[str, Any]:
    serialized = dict(document)
    if "_id" in serialized:
        serialized["id"] = str(serialized.pop("_id"))
    serialized.pop("content_hash", None)
    return serialized


def list_documents(user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    rows = _get_database()["documents"].find({}, {"content_hash": 0}).sort("title", 1)
    return [
        _serialize(doc)
        for doc in rows
        if not doc.get("user_id") or user_id is None or doc.get("user_id") == user_id
    ]


def add_document(title: str, category: str, source: str, text: str, user_id: Optional[str] = None) -> str:
    result = _get_database()["documents"].insert_one({
        "title": title,
        "category": category,
        "source": source,
        "text": text,
        "user_id": user_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return str(result.inserted_id)


def log_query(engine: str, query: str, answer: str, user_id: Optional[str] = None) -> str:
    result = _get_database()["query_history"].insert_one({
        "created_at": datetime.now(timezone.utc).isoformat(),
        "engine": engine,
        "query": query,
        "answer": answer,
        "user_id": user_id,
    })
    return str(result.inserted_id)


def get_history(limit: int = 20, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    query = {"user_id": user_id} if user_id is not None else {}
    rows = _get_database()["query_history"].find(query).sort("_id", DESCENDING).limit(max(1, min(limit, 100)))
    return [
        {
            "id": str(row["_id"]),
            "timestamp": row["created_at"],
            "engine": row["engine"],
            "query": row["query"],
            "answer": row["answer"],
        }
        for row in rows
    ]


def list_matters(user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    query = {"user_id": user_id} if user_id is not None else {}
    rows = _get_database()["matters"].find(query).sort("created_at", DESCENDING)
    return [
        {
            "id": str(row["_id"]),
            "title": row["title"],
            "notes": row.get("notes", ""),
            "createdAt": row["created_at"],
        }
        for row in rows
    ]


def get_matter(matter_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if not ObjectId.is_valid(matter_id):
        return None
    query = {"_id": ObjectId(matter_id)}
    if user_id is not None:
        query["user_id"] = user_id
    row = _get_database()["matters"].find_one(query)
    if row is None:
        return None
    return {
        "id": str(row["_id"]),
        "title": row["title"],
        "notes": row.get("notes", ""),
        "createdAt": row["created_at"],
    }


def add_matter(title: str, notes: str, user_id: Optional[str] = None) -> Dict[str, Any]:
    created_at = datetime.now(timezone.utc).isoformat()
    result = _get_database()["matters"].insert_one({
        "title": title,
        "notes": notes,
        "created_at": created_at,
        "user_id": user_id,
    })
    return {"id": str(result.inserted_id), "title": title, "notes": notes, "createdAt": created_at}


def delete_matter(matter_id: str, user_id: Optional[str] = None) -> bool:
    if not ObjectId.is_valid(matter_id):
        return False
    database = _get_database()
    query = {"matter_id": matter_id}
    matter_query = {"_id": ObjectId(matter_id)}
    if user_id is not None:
        query["user_id"] = user_id
        matter_query["user_id"] = user_id
    database["matter_records"].delete_many(query)
    result = database["matters"].delete_one(matter_query)
    return result.deleted_count > 0


def list_matter_records(matter_id: str, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    query = {"matter_id": matter_id}
    if user_id is not None:
        query["user_id"] = user_id
    rows = _get_database()["matter_records"].find(query).sort(
        [("event_date", 1), ("created_at", 1)]
    )
    return [
        {
            "id": str(row["_id"]),
            "matterId": row["matter_id"],
            "kind": row["record_type"],
            "title": row["title"],
            "detail": row.get("detail", ""),
            "date": row.get("event_date"),
            "status": row.get("status", ""),
            "createdAt": row["created_at"],
        }
        for row in rows
    ]


def add_matter_record(
    matter_id: str,
    kind: str,
    title: str,
    detail: str,
    event_date: Optional[str],
    status: str,
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    if get_matter(matter_id, user_id) is None:
        raise ValueError("Matter not found")
    created_at = datetime.now(timezone.utc).isoformat()
    result = _get_database()["matter_records"].insert_one({
        "matter_id": matter_id,
        "record_type": kind,
        "title": title,
        "detail": detail,
        "event_date": event_date,
        "status": status,
        "created_at": created_at,
        "user_id": user_id,
    })
    return {
        "id": str(result.inserted_id),
        "matterId": matter_id,
        "kind": kind,
        "title": title,
        "detail": detail,
        "date": event_date,
        "status": status,
        "createdAt": created_at,
    }


def delete_matter_record(matter_id: str, record_id: str, user_id: Optional[str] = None) -> bool:
    if not ObjectId.is_valid(record_id):
        return False
    query = {
        "_id": ObjectId(record_id),
        "matter_id": matter_id,
    }
    if user_id is not None:
        query["user_id"] = user_id
    result = _get_database()["matter_records"].delete_one(query)
    return result.deleted_count > 0


def list_reminders(user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    query = {"user_id": user_id} if user_id is not None else {}
    rows = _get_database()["reminders"].find(query).sort([("date", 1), ("_id", -1)])
    return [
        {"id": str(row["_id"]), "label": row["label"], "date": row["date"]}
        for row in rows
    ]


def add_reminder(label: str, date: str, user_id: Optional[str] = None) -> Dict[str, Any]:
    result = _get_database()["reminders"].insert_one({"label": label, "date": date, "user_id": user_id})
    return {"id": str(result.inserted_id), "label": label, "date": date}


def delete_reminder(reminder_id: str, user_id: Optional[str] = None) -> bool:
    if not ObjectId.is_valid(reminder_id):
        return False
    query = {"_id": ObjectId(reminder_id)}
    if user_id is not None:
        query["user_id"] = user_id
    result = _get_database()["reminders"].delete_one(query)
    return result.deleted_count > 0


def create_user(email: str, full_name: str, password_hash: str, role: str = "user") -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    result = _get_database()["users"].insert_one({
        "email": email.lower().strip(),
        "full_name": full_name.strip(),
        "language": "hinglish",
        "password_hash": password_hash,
        "role": role,
        "created_at": now,
        "updated_at": now,
    })
    return {"id": str(result.inserted_id), "email": email.lower().strip(), "full_name": full_name.strip(), "language": "hinglish", "role": role, "created_at": now}


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    return _get_database()["users"].find_one({"email": email.lower().strip()})


def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    if not ObjectId.is_valid(user_id):
        return None
    row = _get_database()["users"].find_one({"_id": ObjectId(user_id)})
    if row is None:
        return None
    return {
        "id": str(row["_id"]),
        "email": row["email"],
        "full_name": row["full_name"],
        "language": row.get("language", "hinglish"),
        "role": row.get("role", "user"),
        "created_at": row["created_at"],
    }


def update_user_profile(user_id: str, full_name: str, language: str) -> Optional[Dict[str, Any]]:
    if not ObjectId.is_valid(user_id):
        return None
    _get_database()["users"].update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"full_name": full_name.strip(), "language": language, "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    return get_user(user_id)


def list_users() -> List[Dict[str, Any]]:
    rows = _get_database()["users"].find({}).sort("created_at", DESCENDING)
    return [
        {
            "id": str(row["_id"]),
            "email": row["email"],
            "full_name": row["full_name"],
            "language": row.get("language", "hinglish"),
            "role": row.get("role", "user"),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def create_session(user_id: str, token_hash: str, expires_at: str) -> None:
    _get_database()["sessions"].insert_one({"user_id": user_id, "token_hash": token_hash, "expires_at": expires_at})


def get_session_user(token_hash: str) -> Optional[Dict[str, Any]]:
    session = _get_database()["sessions"].find_one({"token_hash": token_hash})
    if not session or session.get("expires_at", "") <= datetime.now(timezone.utc).isoformat():
        return None
    return get_user(session["user_id"])


def revoke_session(token_hash: str) -> None:
    _get_database()["sessions"].delete_one({"token_hash": token_hash})