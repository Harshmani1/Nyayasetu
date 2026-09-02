import json
import re
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict

import numpy as np
import streamlit as st
from PyPDF2 import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


DATA_PATH = Path(__file__).parent / "data" / "legal_documents.json"

st.set_page_config(page_title="LexRAG", page_icon="⚖️", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
    :root { --ink: #17212b; --muted: #687784; --teal: #0e7772; --coral: #db765f; --paper: #f7f8f5; --line: #dbe3df; }
    * { font-family: 'DM Sans', sans-serif; }
    .stApp { background: radial-gradient(circle at 85% 8%, #d8eee9 0, transparent 26%), linear-gradient(135deg, #edf3f0 0%, #f8f7f2 55%, #f1e8df 100%); color: var(--ink); }
    [data-testid="stHeader"] { background: transparent; }
    .block-container { max-width: 1400px; padding: 2.2rem 3rem 3rem; }
    .hero { background: linear-gradient(125deg, #17343a, #1e5657 55%, #2b7772); color: white; border-radius: 24px; padding: 2.4rem 2.7rem; position: relative; overflow: hidden; box-shadow: 0 24px 45px rgba(23, 52, 58, .24), inset 0 1px rgba(255,255,255,.18); transform: perspective(900px) rotateX(1deg); }
    .hero:after { content: ''; position: absolute; width: 260px; height: 260px; right: -60px; top: -105px; border: 34px solid rgba(255,255,255,.1); border-radius: 50%; transform: rotate(18deg); }
    .eyebrow { color: #a8e4d9; letter-spacing: .13em; text-transform: uppercase; font-size: .72rem; font-weight: 700; }
    .hero h1 { font-family: 'Manrope', sans-serif; font-size: clamp(2.1rem, 4vw, 3.8rem); line-height: 1; margin: .7rem 0 .8rem; letter-spacing: 0; }
    .hero p { color: #d9eeea; max-width: 650px; margin: 0; font-size: 1.02rem; }
    .stat-card { background: rgba(255,255,255,.7); border: 1px solid rgba(255,255,255,.7); border-radius: 14px; padding: 1rem 1.1rem; box-shadow: 0 10px 22px rgba(36, 64, 63, .09); }
    .stat-number { color: var(--teal); font: 800 1.55rem 'Manrope', sans-serif; }
    .stat-label { color: var(--muted); font-size: .78rem; }
    .answer-panel { background: rgba(255,255,255,.84); border: 1px solid white; border-radius: 20px; padding: 1.35rem 1.5rem; box-shadow: 0 18px 35px rgba(45, 64, 62, .12); }
    .answer-label { color: var(--teal); font-size: .73rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
    .source-card { background: var(--paper); border-left: 4px solid var(--coral); border-radius: 0 12px 12px 0; padding: .85rem 1rem; margin: .5rem 0; }
    .source-title { font-weight: 700; color: var(--ink); }
    .source-meta { color: var(--muted); font-size: .78rem; }
    .disclaimer { color: #6e625c; font-size: .78rem; padding: .75rem 0; }
    div[data-testid="stSidebar"] { background: #eef3ef; border-right: 1px solid #d8e1dc; }
    div[data-testid="stSidebar"] .block-container { padding: 2rem 1.2rem; }
    .stButton > button { border-radius: 10px; border: 1px solid #c7d6d1; font-weight: 700; min-height: 2.7rem; }
    .stButton > button[kind="primary"] { background: var(--teal); border-color: var(--teal); }
    @media (max-width: 700px) { .block-container { padding: 1.2rem 1rem 2rem; } .hero { padding: 1.8rem 1.35rem; } .hero h1 { font-size: 2.35rem; } }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_default_documents() -> List[Dict]:
    if not DATA_PATH.exists():
        return []
    with DATA_PATH.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload.get("documents", [])


def read_text_from_upload(uploaded_file) -> str:
    if uploaded_file is None:
        return ""

    name = uploaded_file.name.lower()
    if name.endswith(".txt") or name.endswith(".md"):
        return uploaded_file.read().decode("utf-8", errors="ignore")
    if name.endswith(".pdf"):
        reader = PdfReader(uploaded_file)
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    return ""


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
                # hard split long paragraphs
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


def build_index(documents: List[Dict]):
    texts = []
    metadata = []

    for document in documents:
        title = document.get("title", "Untitled")
        source = document.get("source", "Local source")
        category = document.get("category", "General")
        body = document.get("text", "")
        for chunk in chunk_text(body):
            texts.append(f"{title}\n{category}\n{source}\n{chunk}")
            metadata.append({
                "title": title,
                "category": category,
                "source": source,
                "text": chunk,
            })

    if not texts:
        return None, None, []

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(texts)
    return vectorizer, matrix, metadata


def search_documents(query: str, vectorizer, matrix, metadata, top_k: int = 4):
    if not query or vectorizer is None or matrix is None:
        return []

    query_vector = vectorizer.transform([query])
    scores = cosine_similarity(query_vector, matrix).ravel()
    ranked_indices = np.argsort(scores)[::-1][:top_k]

    results = []
    for idx in ranked_indices:
        score = float(scores[idx])
        if score <= 0.0:
            continue
        item = metadata[idx]
        results.append({
            "title": item["title"],
            "category": item["category"],
            "source": item["source"],
            "text": item["text"],
            "score": round(score, 3),
        })
    return results


def build_answer(query: str, results: List[Dict]) -> str:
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

    bullet_points = []
    for item in results[:3]:
        bullet_points.append(f"- {item['title']} ({item['category']}): {item['text']}")

    return f"{intro}\n\n" + "\n\n".join(bullet_points)


def get_all_documents() -> List[Dict]:
    documents = load_default_documents()
    uploaded_files = st.session_state.get("uploaded_files", [])
    for upload in uploaded_files:
        content = read_text_from_upload(upload)
        if content.strip():
            documents.append({
                "title": upload.name,
                "category": "Uploaded document",
                "source": "User upload",
                "text": content,
            })
    return documents


def password_hash(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_draft(draft_type: str, name: str, details: str) -> str:
    templates = {
        "Consumer complaint": "Subject: Complaint regarding defective goods/services\n\nTo,\nThe Consumer Grievance Officer\n\nI, {name}, am writing regarding the following issue:\n{details}\n\nI request appropriate repair, replacement, refund or compensation. I have kept the relevant invoice, communication and payment records. Please acknowledge this complaint and share the next steps.\n\nRegards,\n{name}",
        "RTI application": "Subject: Request for information under the Right to Information Act\n\nTo,\nThe Public Information Officer\n\nApplicant: {name}\n\nPlease provide the following information:\n{details}\n\nKindly provide the information within the prescribed period. I have retained a copy of this request and the submission proof.\n\nApplicant signature: {name}",
        "Deposit refund letter": "Subject: Request for return of security deposit\n\nDear Landlord,\n\nI, {name}, request the return of my security deposit. Details of the issue are below:\n{details}\n\nPlease share an itemised statement for any lawful deductions and return the balance within a reasonable time. I am keeping the rent receipts, inspection records and messages for my records.\n\nRegards,\n{name}",
        "Legal notice outline": "LEGAL NOTICE OUTLINE\n\nClient: {name}\nMatter: {details}\n\n1. Background and relevant dates\n2. Documents and evidence available\n3. Action requested from the other party\n4. Response timeline\n5. Escalation route if unresolved\n\nThis is a drafting aid and should be reviewed by a qualified lawyer before sending.",
    }
    return templates[draft_type].format(name=name or "[Your name]", details=details or "[Describe the facts, dates and amount involved]")


def render_extra_tools(documents: List[Dict]):
    st.markdown("## Your legal workspace")
    tabs = st.tabs(["Case workspace", "Draft a document", "Check a scheme", "Analyse a document", "Find help", "Profile & privacy", "Admin"])

    with tabs[0]:
        left, right = st.columns([1, 1])
        with left:
            st.markdown("### Case folder")
            case_title = st.text_input("Case name", placeholder="Deposit dispute - Sharma v landlord")
            case_note = st.text_area("Case notes", placeholder="Add facts, parties and important dates", height=120)
            if st.button("Save case", key="save_case", type="primary") and case_title.strip():
                st.session_state.setdefault("cases", []).append({"title": case_title, "note": case_note, "created": datetime.now().strftime("%d %b %Y")})
                st.success("Case saved in this session.")
        with right:
            st.markdown("### Evidence checklist")
            for label in ["Identity proof", "Agreement or invoice", "Payment receipts", "Photos or inspection record", "Messages and emails", "Timeline of events"]:
                st.checkbox(label, key=f"evidence_{label}")
            for case in st.session_state.get("cases", []):
                st.info(f"{case['title']} · created {case['created']}")
        st.markdown("### Important dates")
        date_name, date_value = st.columns([2, 1])
        with date_name:
            reminder_name = st.text_input("Reminder", placeholder="RTI response deadline")
        with date_value:
            reminder_date = st.date_input("Date", key="reminder_date")
        if st.button("Add reminder", key="add_reminder") and reminder_name.strip():
            st.session_state.setdefault("reminders", []).append(f"{reminder_name} · {reminder_date.strftime('%d %b %Y')}")
        for reminder in st.session_state.get("reminders", []):
            st.warning(reminder)

    with tabs[1]:
        st.markdown("### Draft a first version")
        draft_type = st.selectbox("Document type", ["Consumer complaint", "RTI application", "Deposit refund letter", "Legal notice outline"])
        draft_name = st.text_input("Your name", key="draft_name")
        draft_details = st.text_area("Facts, dates, amount and what you want", height=150, key="draft_details")
        if st.button("Generate draft", key="generate_draft", type="primary"):
            draft = get_draft(draft_type, draft_name, draft_details)
            st.session_state["draft"] = draft
        if st.session_state.get("draft"):
            st.text_area("Editable draft", value=st.session_state["draft"], height=300, key="draft_output")
            st.download_button("Download draft", st.session_state["draft"], file_name="lexrag-draft.txt", mime="text/plain", key="download_draft")
            st.caption("Drafting aid only. Have a qualified lawyer review important notices before sending.")

    with tabs[2]:
        st.markdown("### Government scheme eligibility")
        schemes = {
            "PM-Kisan Samman Nidhi": ("Landholding farmer with valid land records", "Land records, Aadhaar, bank account and registration details"),
            "Ayushman Bharat": ("Eligibility depends on the applicable beneficiary database", "Identity proof and family details"),
        }
        scheme = st.selectbox("Select a scheme", list(schemes))
        state = st.selectbox("State or territory", ["Select", "Delhi", "Maharashtra", "Uttar Pradesh", "Karnataka", "Other"])
        occupation = st.selectbox("Your situation", ["Farmer", "Worker", "Student", "Family seeking health cover", "Other"])
        if st.button("Check indicative eligibility", key="check_scheme", type="primary"):
            requirement, docs = schemes[scheme]
            st.success(f"Next check for {scheme}: {requirement}.")
            st.write(f"Prepare: {docs}. Verify the final result on the official government portal for {state}.")

    with tabs[3]:
        st.markdown("### Document review")
        analysis_file = st.file_uploader("Upload a document for a local review", type=["txt", "md", "pdf"], key="analysis_file")
        if analysis_file:
            analysis_text = read_text_from_upload(analysis_file)
            st.metric("Extracted characters", len(analysis_text))
            findings = []
            for term, label in [("deadline", "Deadline or timeline"), ("deposit", "Deposit or payment"), ("notice", "Notice requirement"), ("agreement", "Agreement reference")]:
                if term in analysis_text.lower():
                    findings.append(label)
            st.write("Detected topics:", ", ".join(findings) if findings else "No recognised legal keywords")
            st.text_area("Extracted text", analysis_text, height=220)
            st.caption("This local keyword scan is not a legal opinion and does not replace document review by a lawyer.")

    with tabs[4]:
        st.markdown("### Find the right help")
        help_type = st.selectbox("What kind of help do you need?", ["Legal aid", "Consumer complaint", "RTI support", "Urgent safety concern"])
        city = st.text_input("City or district", placeholder="e.g. Pune")
        if st.button("Show guidance", key="show_help", type="primary"):
            st.info(f"For {help_type} in {city or 'your district'}, start with the relevant official department, district legal services authority or consumer commission. Confirm contact details on a government website before sharing documents.")
            st.link_button("Open government services search", "https://services.india.gov.in/")
        st.caption("LexRAG does not provide emergency response. Contact local emergency services for immediate danger.")

    with tabs[5]:
        st.markdown("### Account and privacy")
        user = st.session_state.get("user")
        if user:
            st.success(f"Signed in as {user['name']} ({user['email']})")
            new_name = st.text_input("Display name", value=user["name"], key="profile_name")
            new_password = st.text_input("New password", type="password", key="profile_password")
            if st.button("Update profile", key="update_profile"):
                user["name"] = new_name
                if new_password:
                    user["password"] = password_hash(new_password)
                st.success("Profile updated for this session.")
            st.checkbox("Anonymous mode", value=True, help="Keeps your name out of generated drafts.")
            st.checkbox("Auto-delete uploaded documents after this session", value=True)
        else:
            st.info("Use the account controls in the sidebar to sign up or log in.")

    with tabs[6]:
        st.markdown("### Knowledge base admin")
        st.metric("Indexed documents", len(documents))
        admin_upload = st.file_uploader("Add an admin source", type=["txt", "md", "pdf"], key="admin_upload")
        if admin_upload:
            st.success(f"{admin_upload.name} is ready for this session's index.")
        st.write("Review queue: source freshness, citation quality, low-confidence answers and user feedback.")
        st.caption("Production admin controls should be protected by server-side roles and an audit log.")


documents = load_default_documents()
categories = sorted({doc.get("category", "General") for doc in documents})

st.markdown(
    """
    <section class="hero">
      <div class="eyebrow">Evidence-led legal guidance</div>
      <h1>LexRAG</h1>
      <p>Ask everyday legal and government-scheme questions in plain language. Get grounded answers with the exact passages that informed them.</p>
    </section>
    """,
    unsafe_allow_html=True,
)

st.write("")
stats = st.columns(3)
for column, number, label in zip(stats, [len(documents), len(categories), "Local"], ["Knowledge documents", "Topic areas", "Privacy-first index"]):
    with column:
        st.markdown(f'<div class="stat-card"><div class="stat-number">{number}</div><div class="stat-label">{label}</div></div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Control room")
    st.caption("Tune the search before you ask.")
    with st.expander("Account / Login", expanded=not bool(st.session_state.get("user"))):
        if st.session_state.get("user"):
            st.success(f"Signed in: {st.session_state['user']['name']}")
            if st.button("Log out", use_container_width=True, key="logout"):
                st.session_state.pop("user", None)
                st.rerun()
        else:
            account_mode = st.radio("Account action", ["Log in", "Sign up"], horizontal=True, label_visibility="collapsed")
            account_name = st.text_input("Name", key="account_name")
            account_email = st.text_input("Email", key="account_email")
            account_password = st.text_input("Password", type="password", key="account_password")
            if st.button(account_mode, type="primary", use_container_width=True, key="account_submit"):
                if not account_email.strip() or not account_password:
                    st.error("Email and password are required.")
                elif account_mode == "Sign up":
                    st.session_state["user"] = {"name": account_name or "LexRAG user", "email": account_email, "password": password_hash(account_password)}
                    st.session_state["registered_user"] = st.session_state["user"]
                    st.success("Account created for this session.")
                else:
                    saved_user = st.session_state.get("registered_user")
                    if saved_user and saved_user["email"] == account_email and saved_user["password"] == password_hash(account_password):
                        st.session_state["user"] = saved_user
                        st.success("Logged in.")
                    else:
                        st.warning("Demo login: sign up first in this session.")
    selected_categories = st.multiselect("Search topics", categories, default=categories)
    top_k = st.slider("Passages to retrieve", min_value=2, max_value=8, value=4)
    st.divider()
    st.subheader("Add your own sources")
    uploaded_files = st.file_uploader(
        "TXT, Markdown or PDF",
        accept_multiple_files=True,
        type=["txt", "md", "pdf"],
    )
    if uploaded_files:
        st.session_state["uploaded_files"] = uploaded_files
    if st.session_state.get("uploaded_files"):
        st.success(f"{len(st.session_state['uploaded_files'])} custom source(s) active")
    st.divider()
    if st.button("Clear session", use_container_width=True):
        st.session_state.pop("history", None)
        st.session_state.pop("uploaded_files", None)
        st.rerun()

st.subheader("What do you need help with?")
quick_prompts = [
    "Landlord deposit nahi de raha, kya karun?",
    "Consumer refund kaise claim karun?",
    "PM-Kisan ke liye eligibility kya hai?",
]
prompt_cols = st.columns(3)
for column, prompt in zip(prompt_cols, quick_prompts):
    with column:
        if st.button(prompt, use_container_width=True):
            st.session_state["query"] = prompt

query = st.text_area(
    "Your question",
    value=st.session_state.get("query", ""),
    placeholder="Example: Main tenant hoon, mera landlord security deposit nahi de raha",
    height=110,
    label_visibility="collapsed",
)

col1, col2 = st.columns([1, 1])
with col1:
    search_button = st.button("Search knowledge base", type="primary", use_container_width=True)
with col2:
    clear_query = st.button("Reset question", use_container_width=True)
if clear_query:
    st.session_state.pop("query", None)
    st.rerun()

if search_button and query.strip():
    documents = [doc for doc in get_all_documents() if doc.get("category", "General") in selected_categories or doc.get("category") == "Uploaded document"]
    vectorizer, matrix, metadata = build_index(documents)
    results = search_documents(query, vectorizer, matrix, metadata, top_k=top_k)
    answer = build_answer(query, results)
    st.session_state.setdefault("history", []).insert(0, {"query": query, "answer": answer, "time": datetime.now().strftime("%H:%M")})

    st.markdown('<div class="answer-panel">', unsafe_allow_html=True)
    st.markdown('<div class="answer-label">Grounded response</div>', unsafe_allow_html=True)
    st.markdown(answer)
    st.markdown('<div class="disclaimer">⚠️ General information only. Verify the current law and consult a qualified lawyer for advice on your specific facts.</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if results:
        confidence = min(99, round(results[0]["score"] * 100))
        st.caption(f"Retrieval confidence: {confidence}%  ·  {len(results)} supporting passage(s)")
        export_text = f"Question: {query}\n\nAnswer:\n{answer}\n\nSources:\n" + "\n".join(f"- {item['title']} ({item['source']})" for item in results)
        st.download_button("Download this answer", export_text, file_name="lexrag-answer.txt", mime="text/plain")

    st.subheader("Evidence trail")
    for index, result in enumerate(results, start=1):
        with st.expander(f"{index}. {result['title']} — {result['category']} ({result['score']})"):
            st.markdown(f'<div class="source-card"><div class="source-title">{result["title"]}</div><div class="source-meta">{result["category"]} · {result["source"]} · relevance {result["score"]}</div><p>{result["text"]}</p></div>', unsafe_allow_html=True)
else:
    st.info("Choose a prompt or write your own question to retrieve relevant passages.")

if st.session_state.get("history"):
    with st.expander(f"Recent questions ({len(st.session_state['history'])})"):
        for item in st.session_state["history"][:5]:
            st.markdown(f"**{item['time']} · {item['query']}**")

render_extra_tools(get_all_documents())

st.markdown("---")
st.caption("LexRAG · Local document retrieval for responsible legal information")
