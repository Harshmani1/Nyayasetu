# NyayaSetu

NyayaSetu is an Indian legal information workspace built with React, Vite, FastAPI, and retrieval-augmented generation (RAG). It retrieves provisions from live India Code and a curated local corpus, then uses Gemini to explain only the retrieved material with source citations. Workspace data uses MongoDB Atlas when a valid URI is configured and otherwise persists locally in SQLite.

> **Important scope limit:** NyayaSetu is not a lawyer, legal-advice service, or complete/current database of Indian law. Its included guides are secondary summaries and may be incomplete, outdated, or inapplicable to a state or a person's facts. Verify statutes, amendments, rules, deadlines, and procedure with an official source or qualified lawyer. For immediate danger, call 112.

## Run locally

Requirements: Python 3.10+ and Node.js 20.19+ or 22.12+. MongoDB Atlas is optional; SQLite is used automatically for local development when no valid Atlas URI is configured.

The Windows launcher starts the API on port 8001 and the Vite app on port 5173:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\run-project.ps1
```

Or start each service in its own PowerShell terminal:

```powershell
# Project root: install Python dependencies once, then start the API
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

```powershell
# Frontend directory
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The API health check and interactive docs are at `http://127.0.0.1:8001/health` and `http://127.0.0.1:8001/docs`.

Account registration and login are available in the web app. The first administrator account is assigned only when its email matches `ADMIN_EMAIL` in `backend/.env`; configure this before signing up that account. All other registrations receive the user role. Private matters, reminders, query history, and uploaded references require a valid session and are scoped to the signed-in account. Sessions last 30 days. This local prototype does not provide email verification or password recovery.

To use Atlas, put a real connection URI in `MONGODB_URI` in the ignored `backend/.env` file, allow the machine in Atlas Network Access, and use a database user with read/write access. URL-encode special characters in the database password. `MONGO_URI` and the existing `NAYAYSETU_DB` setting are also accepted. Values containing literal `<...>` template placeholders are ignored and SQLite is used instead. Never commit or share the real `.env` file.

To enable Gemini, add your key directly to `backend/.env` (never commit or share this file):

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

Install dependencies with `python -m pip install -r requirements.txt`, then restart the API. The React RAG Advisor explicitly sends `engine: "gemini"`; the API retrieves live India Code provisions and local passages before Gemini explains them with citations. If Gemini is not configured or its request fails, the advisor returns a clear error; it does not silently switch models or present excerpts as a generated explanation. Requests with no relevant sources do not call Gemini. The API also accepts `engine: "auto"` for other clients, which selects a configured provider.

The API uses the `documents`, `query_history`, `matters`, `reminders`, and `matter_records` collections in Atlas, or equivalent tables in `database/data/nyayasetu_local.db` when running locally. The repository includes 11 citizen guides and 26 full-text Central Act snapshots in `database/data/docs/`; these 37 sources are idempotently seeded or refreshed at API startup. The five demo records in `database/data/legal_documents.json` are not loaded. To refresh the 26 pinned Act texts from India Code, run `venv\Scripts\python.exe backend\ingest_india_code.py`, then restart the API to rebuild its in-memory retrieval index.

## What works

- **RAG Advisor:** retrieves from live India Code and the local reference store, then uses Gemini to explain those passages with citations. It is a retrieval-grounded legal information workflow, not open-ended chat or a lawyer.
- **Legal reference library:** searches the local notes and links to official legislation, Gazette, court, legal-aid, consumer, RTI, and cybercrime resources.
- **Matter workspace:** stores matters, dated chronology entries, evidence references, and next-step status; export an editable text case brief. Evidence files are not uploaded.
- **Research journal:** searches prior advisor questions and answers saved by the API.
- **Reminders:** persists dates through the API in Atlas or local SQLite.
- **Document check:** scans `.txt` and `.md` files up to 2 MB in the browser for date, amount, and selected keyword patterns. It does not interpret clauses or upload the file.
- **Drafts:** builds editable starting points for common letters and an RTI request; drafts can be downloaded as text.
- **Responsive interface:** desktop and mobile navigation, keyboard focus states, reduced-motion support, a multi-section footer, and a CSS 3D legal-book illustration.

## Data coverage and verification

The bundled corpus has 11 topic guides covering constitutional/civil rights, criminal procedure, consumer protection, cyber law, family law, government schemes/social welfare, labour rights, motor vehicles, property/land, RTI, and tenant rights, plus full-text snapshots of 26 selected Central Acts. Imported Act files preserve their India Code record link, catalog metadata, retrieval time, and any "as on" date found in the source text. The snapshots may still omit subsequent amendments, commencement notifications, rules, and state-specific procedure. This is **not** the full text of every one of the 847 Acts or 15,528 subordinate legislations listed by India Code, nor a database of every judgment or current scheme. Retrieval scores are similarity scores, not legal confidence scores.

For authoritative, current material, use the primary source relevant to the issue:

- [India Code](https://www.indiacode.nic.in/) — central and state legislation
- [e-Gazette of India](https://egazette.gov.in/) — official notifications
- [Supreme Court of India](https://www.sci.gov.in/) and [eCourts services](https://services.ecourts.gov.in/)
- [NALSA](https://nalsa.gov.in/) — national legal-services and legal-aid information
- [RTI Online](https://rtionline.gov.in/) — central public authorities; state processes may differ
- [National Consumer Helpline](https://consumerhelpline.gov.in/)
- [National Cyber Crime Reporting Portal](https://cybercrime.gov.in/)
- [MyScheme](https://www.myscheme.gov.in/) — scheme discovery; confirm details with the administering authority
- [Emergency response 112](https://112.gov.in/)

When adding a text guide, put it under `database/data/docs/` and include `TITLE:`, `SOURCE:`, and optionally `CATEGORY:` lines. Local files are added or refreshed at API startup. The India Code importer only refreshes the pinned Acts in `database/data/india_code_acts.json`; review its output and the official source status before distributing a snapshot.

## Privacy and security

This project is a local prototype, not an encrypted or professionally managed case-management system. Sign-in uses salted PBKDF2 password hashes and 30-day bearer sessions; private workspace records are scoped to the signed-in account. Configure `ADMIN_EMAIL` in `backend/.env` before registering the administrator account. There is no email verification or password recovery, and the browser stores the session token in local storage. Atlas or SQLite stores matter notes, chronology entries, evidence references, reminders, legal references, and query history. When using Gemini, questions and retrieved excerpts are also sent to Google's Gemini API. Do not enter sensitive personal, medical, financial, or case-identifying information. Do not expose the API publicly without secure transport, retention controls, and a security review.

## Development checks

```powershell
venv\Scripts\python.exe -m pytest tests/test_backend.py -q
cd frontend
npm run lint
npm run build
```

## API

- `GET /health` — service status
- `GET /documents` — searchable reference records
- `POST /documents` — add a reference record
- `POST /query` — retrieve and generate a source-grounded answer (`engine: "auto"`, `"gemini"`, `"openai"`, `"ollama"`, or retrieval-only `"tfidf"`)
- `GET /history` — recent locally stored queries
- `GET/POST /matters`, `DELETE /matters/{id}` — matters persisted in Atlas or local SQLite
- `GET/POST /matters/{id}/records`, `DELETE /matters/{id}/records/{record_id}` — matter chronology, evidence references, and next steps
- `GET/POST /reminders`, `DELETE /reminders/{id}` — reminders persisted in Atlas or local SQLite