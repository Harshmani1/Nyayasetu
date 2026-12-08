import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from bson import ObjectId
from fastapi.testclient import TestClient

from backend import database
from backend import main as api
from backend.config import GEMINI_MODEL
from backend.main import build_prompt_for_language, generate_ai_answer, resolve_engine
from backend.retrieval import TfidfEngine


class FakeCursor:
    def __init__(self, documents):
        self.documents = documents

    def sort(self, key_or_list, direction=1):
        fields = key_or_list if isinstance(key_or_list, list) else [(key_or_list, direction)]
        for field, order in reversed(fields):
            self.documents.sort(key=lambda item: item.get(field), reverse=order < 0)
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    def __iter__(self):
        return iter(self.documents)


class FakeCollection:
    def __init__(self):
        self.documents = []

    def create_index(self, *_args, **_kwargs):
        return "fake-index"

    @staticmethod
    def _matches(document, query):
        return all(document.get(key) == value for key, value in query.items())

    @staticmethod
    def _project(document, projection):
        result = dict(document)
        if projection:
            included = [key for key, value in projection.items() if value and key != "_id"]
            if included:
                result = {key: result[key] for key in included if key in result}
                if "_id" in document:
                    result["_id"] = document["_id"]
            else:
                for key, value in projection.items():
                    if not value:
                        result.pop(key, None)
        return result

    def find_one(self, query, projection=None):
        document = next((item for item in self.documents if self._matches(item, query)), None)
        return self._project(document, projection) if document else None

    def update_one(self, query, update, upsert=False):
        document = next((item for item in self.documents if self._matches(item, query)), None)
        if document is None and upsert:
            document = {**query, "_id": ObjectId()}
            document.update(update.get("$setOnInsert", {}))
            self.documents.append(document)
        if document is not None:
            document.update(update.get("$set", {}))

    def find(self, query=None, projection=None):
        query = query or {}
        rows = [self._project(item, projection) for item in self.documents if self._matches(item, query)]
        return FakeCursor(rows)

    def insert_one(self, document):
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    def delete_one(self, query):
        document = next((item for item in self.documents if self._matches(item, query)), None)
        if document:
            self.documents.remove(document)
        return type("DeleteResult", (), {"deleted_count": int(document is not None)})()

    def delete_many(self, query):
        matches = [item for item in self.documents if self._matches(item, query)]
        for document in matches:
            self.documents.remove(document)
        return type("DeleteResult", (), {"deleted_count": len(matches)})()


class FakeDatabase:
    def __init__(self):
        self.collections = {}

    def command(self, _name):
        return {"ok": 1}

    def __getitem__(self, name):
        self.collections.setdefault(name, FakeCollection())
        return self.collections[name]


class BackendFeatureTests(unittest.TestCase):
    def test_signup_login_profile_and_admin_access(self):
        fake_database = FakeDatabase()
        fake_engine = type("FakeEngine", (), {"refresh": lambda self: None})()
        with (
            patch.object(database, "_get_database", return_value=fake_database),
            patch.object(database, "close_db"),
            patch.object(api, "TfidfEngine", return_value=fake_engine),
            patch.object(api, "ADMIN_EMAIL", "admin@example.com"),
        ):
            with TestClient(api.app) as client:
                self.assertEqual(client.get("/matters").status_code, 401)
                signup = client.post("/auth/signup", json={
                    "full_name": "Regular User",
                    "email": "user@example.com",
                    "password": "correct-horse-1",
                })
                self.assertEqual(signup.status_code, 201)
                user_headers = {"Authorization": f"Bearer {signup.json()['token']}"}
                self.assertEqual(signup.json()["user"]["role"], "user")
                self.assertEqual(client.get("/admin/users", headers=user_headers).status_code, 403)

                matter = client.post("/matters", headers=user_headers, json={"title": "My matter"})
                self.assertEqual(matter.status_code, 201)
                login = client.post("/auth/login", json={
                    "email": "USER@example.com",
                    "password": "correct-horse-1",
                })
                self.assertEqual(login.status_code, 200)
                self.assertEqual(client.post("/auth/login", json={
                    "email": "user@example.com",
                    "password": "incorrect-password",
                }).status_code, 401)

                profile = client.patch("/auth/profile", headers=user_headers, json={
                    "full_name": "Updated User",
                    "language": "hindi",
                })
                self.assertEqual(profile.status_code, 200)
                self.assertEqual(profile.json()["full_name"], "Updated User")
                self.assertEqual(profile.json()["language"], "hindi")

                admin_signup = client.post("/auth/signup", json={
                    "full_name": "Site Admin",
                    "email": "admin@example.com",
                    "password": "correct-horse-2",
                })
                self.assertEqual(admin_signup.status_code, 201)
                admin_headers = {"Authorization": f"Bearer {admin_signup.json()['token']}"}
                self.assertEqual(admin_signup.json()["user"]["role"], "admin")
                self.assertEqual(client.get("/matters", headers=admin_headers).json(), [])
                users = client.get("/admin/users", headers=admin_headers)
                self.assertEqual(users.status_code, 200)
                self.assertEqual(len(users.json()), 2)
                self.assertTrue(all("password_hash" not in user for user in users.json()))

                self.assertEqual(client.post("/auth/logout", headers=user_headers).status_code, 204)
                self.assertEqual(client.get("/auth/me", headers=user_headers).status_code, 401)

    def test_language_prompt_for_hinglish(self):
        prompt = build_prompt_for_language("hinglish")
        self.assertIn("Hinglish", prompt)
        self.assertIn("legal", prompt.lower())

    def test_engine_resolution_prefers_openai_when_api_key_exists(self):
        self.assertEqual(resolve_engine("auto", "gemini-test-key", "openai-test-key"), "gemini")
        self.assertEqual(resolve_engine("auto", "", "openai-test-key"), "openai")
        self.assertEqual(resolve_engine("auto", "", ""), "ollama")

    def test_gemini_generates_from_retrieved_sources(self):
        from google.genai import types

        source = {
            "title": "The Bharatiya Nyaya Sanhita, 2023",
            "category": "Criminal law",
            "section": "Section 303: Theft",
            "source": "India Code official record",
            "text": "Whoever commits theft shall be punished as provided in this section.",
        }
        with patch("backend.main.GEMINI_API_KEY", "test-key"), patch("google.genai.Client") as client_class:
            client = client_class.return_value.__enter__.return_value
            client.models.generate_content.return_value.text = (
                "Section 303 defines the relevant theft provision."
            )
            answer = generate_ai_answer("What is section 303?", [source], "gemini", "english")

        self.assertIn("not legal advice", answer.lower())
        call = client.models.generate_content.call_args.kwargs
        self.assertEqual(call["model"], GEMINI_MODEL)
        self.assertIn("Section 303: Theft", call["contents"])
        self.assertIsInstance(call["config"], types.GenerateContentConfig)
        client_class.return_value.__exit__.assert_called_once()

    def test_query_uses_gemini_for_source_grounded_auto_mode(self):
        source = {
            "title": "The Bharatiya Nyaya Sanhita, 2023",
            "category": "Criminal law",
            "section": "Section 303: Theft",
            "source": "India Code official record",
            "text": "Official provision text.",
        }

        class FakeRetrieval:
            @staticmethod
            def search(query, top_k):
                return []

            @staticmethod
            def generate_followup_questions(query):
                return []

        with (
            patch.object(api, "_tfidf_engine", FakeRetrieval()),
            patch.object(api, "search_india_code", return_value=[source]),
            patch.object(api, "GEMINI_API_KEY", "test-key"),
            patch.object(api, "OPENAI_API_KEY", ""),
            patch.object(api, "generate_ai_answer", return_value="Grounded answer."),
            patch.object(database, "log_query"),
        ):
            response = api.query(api.QueryIn(query="What is section 303?", language="english"), {"id": "test-user"})

        self.assertEqual(response["model_provider"], "Gemini")
        self.assertEqual(response["official_source_count"], 1)
        self.assertEqual(response["sources"][0]["title"], source["title"])
        self.assertEqual(response["answer_mode"], "Gemini-generated, source-grounded explanation")

    def test_gemini_failure_returns_retrieved_source_fallback(self):
        source = {
            "title": "The Bharatiya Nyaya Sanhita, 2023",
            "category": "Criminal law",
            "section": "Section 303: Theft",
            "source": "India Code official record",
            "text": "Official provision text.",
        }

        class FakeRetrieval:
            @staticmethod
            def search(query, top_k):
                return []

            @staticmethod
            def generate_followup_questions(query):
                return []

            @staticmethod
            def synthesize_answer(query, sources, language):
                return TfidfEngine.synthesize_answer(query, sources, language)

        with (
            patch.object(api, "_tfidf_engine", FakeRetrieval()),
            patch.object(api, "search_india_code", return_value=[source]),
            patch.object(api, "GEMINI_API_KEY", "test-key"),
            patch.object(api, "OPENAI_API_KEY", ""),
            patch.object(api, "generate_ai_answer", side_effect=RuntimeError("provider unavailable")),
            patch("backend.main.ollama.chat") as ollama_chat,
            patch.object(database, "log_query"),
        ):
            response = api.query(api.QueryIn(query="What is section 303?", language="english"), {"id": "test-user"})

        self.assertEqual(response["answer_mode"], "Retrieved-source fallback")
        self.assertEqual(response["model_provider"], "Gemini unavailable · local fallback")
        self.assertIn("Official provision text", response["answer"])
        ollama_chat.assert_not_called()

    def test_hinglish_burglary_question_retrieves_police_reporting_guide(self):
        guide_path = Path(__file__).resolve().parents[1] / "database" / "data" / "docs" / "criminal_procedure_rights.txt"
        with patch.object(database, "list_documents", return_value=[{
            "title": "Criminal Law & Police Procedure",
            "category": "Criminal law",
            "source": "Citizen reference guide",
            "text": guide_path.read_text(encoding="utf-8"),
        }]):
            engine = TfidfEngine()

        question = "Mere Ghar Me Chori ho gai hai ab kya kare aage"
        sources = engine.search(question, top_k=4)
        answer = engine.synthesize_answer(question, sources, "hinglish")

        self.assertTrue(any("Police Procedure" in source["title"] for source in sources))
        self.assertIn("112", answer)
        self.assertIn("FIR", answer)

    def test_local_sqlite_fallback_runs_without_mongo_uri(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            docs_dir = Path(temp_dir) / "database" / "data" / "docs"
            docs_dir.mkdir(parents=True)
            (docs_dir / "guide.txt").write_text(
                "TITLE: Local test guide\nSOURCE: Test source\nCATEGORY: Test\nLocal reference text.",
                encoding="utf-8",
            )
            with (
                patch.object(database, "MONGO_URI", ""),
                patch.object(database, "DOCS_DIR", docs_dir),
                patch.object(database, "_database", None),
                patch.object(database, "_client", None),
                patch.object(database, "_local_db_conn", None),
            ):
                database.init_db()
                documents = database.list_documents()
                self.assertEqual(len(documents), 1)
                self.assertEqual(documents[0]["title"], "Local test guide")

                matter = database.add_matter("Local matter", "Saved note")
                reminder = database.add_reminder("Local reminder", "2026-10-15")
                record = database.add_matter_record(
                    matter["id"], "evidence", "Rent receipt", "Stored in email", "2026-10-01", ""
                )
                database.log_query("tfidf", "local question", "Local answer")
                self.assertEqual(database.list_matters()[0]["id"], matter["id"])
                self.assertEqual(database.list_reminders()[0]["id"], reminder["id"])
                self.assertEqual(database.list_matter_records(matter["id"])[0]["id"], record["id"])
                self.assertEqual(database.get_history()[0]["answer"], "Local answer")
                self.assertTrue(database.delete_matter(matter["id"]))
                self.assertTrue(database.delete_reminder(reminder["id"]))
                self.assertEqual(database.list_matter_records(matter["id"]), [])
                database.close_db()

    def test_reference_guides_seed_atlas_without_demo_records(self):
        project_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp_dir:
            fake_db = FakeDatabase()
            with patch.object(database, "DOCS_DIR", project_root / "database" / "data" / "docs"), patch.object(
                database, "_get_database", return_value=fake_db
            ):
                database.init_db()
                documents = database.list_documents()
                self.assertEqual(len(documents), 37)
                official_acts = [doc for doc in documents if "India Code (official)" in doc["source"]]
                self.assertEqual(len(official_acts), 26)
                self.assertFalse(any("Sample legal note" in doc["source"] for doc in documents))

                database.init_db()
                self.assertEqual(len(database.list_documents()), 37)

                with patch.object(
                    database,
                    "list_documents",
                    return_value=[{
                        "title": "Labour Rights",
                        "category": "Employment",
                        "source": "Test source",
                        "text": "Employers must pay wages on time. Keep payslips and wage records.",
                    }],
                ):
                    answer, sources = TfidfEngine().answer(
                        "My employer has delayed paying my wages", top_k=5
                    )
                titles = [source["title"] for source in sources]
                self.assertTrue(any("labour" in title.lower() for title in titles))
                self.assertEqual(len(titles), len(set(titles)))
                self.assertIn("not legal advice", answer.lower())

    def test_matters_reminders_and_history_persist_in_mongo_collections(self):
        fake_db = FakeDatabase()
        with patch.object(database, "_get_database", return_value=fake_db):
            matter = database.add_matter("Rental deposit", "Request refund")
            reminder = database.add_reminder("Send follow-up", "2026-10-15")
            database.log_query("gemini", "deposit refund", "Check the written lease.")

            self.assertEqual(database.list_matters()[0]["id"], matter["id"])
            self.assertEqual(database.list_matters()[0]["createdAt"], matter["createdAt"])
            self.assertEqual(database.list_reminders()[0]["id"], reminder["id"])
            self.assertEqual(database.get_history()[0]["engine"], "gemini")
            self.assertTrue(database.delete_matter(matter["id"]))
            self.assertTrue(database.delete_reminder(reminder["id"]))
            self.assertEqual(database.list_matters(), [])
            self.assertEqual(database.list_reminders(), [])

    def test_workspace_api_contracts_use_mongo_records(self):
        matter = {"id": str(ObjectId()), "title": "Rental deposit", "notes": "Follow up", "createdAt": "2026-10-03T00:00:00+00:00"}
        reminder = {"id": str(ObjectId()), "label": "Send letter", "date": "2026-10-15"}
        fake_engine = type("FakeEngine", (), {
            "refresh": lambda self: None,
            "search": lambda self, query, top_k: [],
        })()
        with (
            patch.object(database, "init_db"),
            patch.object(api, "TfidfEngine", return_value=fake_engine),
            patch.object(database, "list_matters", return_value=[matter]),
            patch.object(database, "add_matter", return_value=matter) as add_matter,
            patch.object(database, "delete_matter", return_value=True) as delete_matter,
            patch.object(database, "list_reminders", return_value=[reminder]),
            patch.object(database, "add_reminder", return_value=reminder) as add_reminder,
            patch.object(database, "delete_reminder", return_value=True) as delete_reminder,
        ):
            test_user = {"id": "test-user", "email": "test@example.com", "role": "user", "language": "hinglish"}
            api.app.dependency_overrides[api.get_current_user] = lambda: test_user
            self.addCleanup(api.app.dependency_overrides.clear)
            with TestClient(api.app) as client:
                self.assertEqual(client.get("/matters").json()[0]["id"], matter["id"])
                created_matter = client.post("/matters", json={"title": "Rental deposit", "notes": "Follow up"})
                self.assertEqual(created_matter.status_code, 201)
                self.assertEqual(created_matter.json()["createdAt"], matter["createdAt"])
                self.assertEqual(client.delete(f"/matters/{matter['id']}").status_code, 200)
                self.assertEqual(client.get("/reminders").json()[0]["id"], reminder["id"])
                created_reminder = client.post("/reminders", json={"label": "Send letter", "date": "2026-10-15"})
                self.assertEqual(created_reminder.status_code, 201)
                self.assertEqual(client.delete(f"/reminders/{reminder['id']}").status_code, 200)

        add_matter.assert_called_once_with("Rental deposit", "Follow up", user_id="test-user")
        delete_matter.assert_called_once_with(matter["id"], user_id="test-user")
        add_reminder.assert_called_once_with("Send letter", "2026-10-15", user_id="test-user")
        delete_reminder.assert_called_once_with(reminder["id"], user_id="test-user")

    def test_matter_record_api_contracts(self):
        matter_id = str(ObjectId())
        record = {
            "id": str(ObjectId()),
            "matterId": matter_id,
            "kind": "evidence",
            "title": "Rent receipt",
            "detail": "Stored in email",
            "date": "2026-10-01",
            "status": "",
            "createdAt": "2026-10-03T00:00:00+00:00",
        }
        fake_engine = type("FakeEngine", (), {"refresh": lambda self: None})()
        with (
            patch.object(database, "init_db"),
            patch.object(api, "TfidfEngine", return_value=fake_engine),
            patch.object(database, "get_matter", return_value={"id": matter_id}),
            patch.object(database, "list_matter_records", return_value=[record]),
            patch.object(database, "add_matter_record", return_value=record) as add_record,
            patch.object(database, "delete_matter_record", return_value=True) as delete_record,
        ):
            test_user = {"id": "test-user", "email": "test@example.com", "role": "user", "language": "hinglish"}
            api.app.dependency_overrides[api.get_current_user] = lambda: test_user
            self.addCleanup(api.app.dependency_overrides.clear)
            with TestClient(api.app) as client:
                endpoint = f"/matters/{matter_id}/records"
                self.assertEqual(client.get(endpoint).json()[0]["title"], "Rent receipt")
                created = client.post(endpoint, json={
                    "kind": "evidence",
                    "title": " Rent receipt ",
                    "detail": " Stored in email ",
                    "date": "2026-10-01",
                })
                self.assertEqual(created.status_code, 201)
                self.assertEqual(created.json()["matterId"], matter_id)
                removed = client.delete(f"{endpoint}/{record['id']}")
                self.assertEqual(removed.status_code, 200)
                with patch.object(database, "get_matter", return_value=None):
                    self.assertEqual(client.get(endpoint).status_code, 404)

        add_record.assert_called_once_with(
            matter_id, "evidence", "Rent receipt", "Stored in email", "2026-10-01", "", user_id="test-user"
        )
        delete_record.assert_called_once_with(matter_id, record["id"], user_id="test-user")


if __name__ == "__main__":
    unittest.main()
