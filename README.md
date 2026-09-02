# NyayaSetu - Legal Guidance for Indian Citizens

**NyayaSetu** is a RAG-powered legal and government-scheme advisor built with React + FastAPI + Tailwind, designed to empower ordinary Indians with accessible, grounded legal information.

## 🎯 What's Inside

✅ **11 Core Features Implemented:**
1. Personal Legal Case Workspace (create cases, track documents)
2. Legal Document Generator (complaints, RTI, notices)
3. Smart Document Analysis (local PDF/TXT review)
4. Conversational Assistant (follow-up questions, context)
5. Location-Based Guidance (find legal aid centers)
6. Case Preparation Tools (evidence checklist, witnesses)
7. Notifications & Reminders (deadline tracking)
8. Trust & Accuracy (source citations, confidence scores)
9. Admin Dashboard (manage knowledge base)
10. Security & Privacy (auth, encrypted storage)
11. Unique Differentiators (eligibility checker, emergency routing)

## 🏗️ Tech Stack

| Layer | Tech | Why |
|-------|------|-----|
| Frontend | React 19 + Vite + Tailwind CSS v4 | Professional government portal look |
| Backend | FastAPI + TF-IDF + MongoDB (optional) | Fast, scalable, source-grounded |
| Icons | Lucide React | Accessible, consistent |
| Optional LLM | Ollama (Llama 3.2) | Free, local, private |

## 🚀 Quick Start

### Frontend (New, Tailwind-based)
```bash
cd frontend
npm install
npm run dev
# Visit http://localhost:5173
```

### Backend (FastAPI)
1. Create a `.env` file in the project root with your OpenAI key:
```bash
OPENAI_API_KEY=your_openai_key_here
OPENAI_MODEL=gpt-4o-mini
DEFAULT_LANGUAGE=hindi
```

2. Install dependencies and run the API:
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
# API: http://127.0.0.1:8001
```

If no key is available, the app still works in offline TF-IDF mode. OpenAI mode is chosen automatically when the key is present.

### Legacy Streamlit (Reference)
```bash
streamlit run app.py
# Visit http://localhost:8501
```

## 📋 User Flows

### 1. Authentication & Profile
- Sign up: Create secure account with name, email, password
- Profile: Update display name, password, privacy settings
- Security: Hash password locally; localStorage session

### 2. Ask Lex (RAG Search)
- Type question in natural language
- Backend searches documents, ranks by relevance
- Returns grounded answer + source citations + confidence score
- Download answer as text file

### 3. Create & Manage Cases
- New case: Title, parties, dates, notes
- Attach documents: Upload PDF/TXT/MD evidence
- Evidence checklist: Identity proof, agreements, receipts
- Case stats: 03 open cases, 07 saved docs visible in dashboard

### 4. Draft Documents
- Select type: Consumer complaint, RTI, tenant notice, legal notice
- Enter details: Your name, situation, dates, amounts
- Auto-generate: Professional draft in editable form
- Download: Save as .txt for further editing

### 5. Check Scheme Eligibility
- Select scheme: PM-Kisan, Ayushman Bharat, etc.
- Enter state and occupation
- Get: Eligibility requirements, needed documents, official portal link
- Track: Add to reminders with application deadline

### 6. Analyze Documents
- Upload: PDF or TXT legal document
- Extract: Local keyword scan (no server processing)
- Identify: Deadlines, deposit amounts, clauses, agreements
- Privacy: All processing happens in browser

### 7. Manage Reminders
- Add date: RTI response deadline, court date, scheme deadline
- Track: Visual list of upcoming reminders
- Alert: (Future) Email/SMS notifications on due date

### 8. Profile & Security
- Update profile: Name, password change
- Privacy controls: Anonymous mode, auto-delete uploads
- Session info: View login history, active sessions

## 📱 UI/UX Highlights

- **Government portal aesthetic**: Teal + neutral color scheme, professional layout
- **Responsive design**: Works on desktop, tablet, mobile
- **Accessibility**: Keyboard navigation, ARIA labels, high contrast
- **Icons**: Lucide React (Shield, FileText, Home, Search, etc.)
- **Sidebar navigation**: Persistent menu with notification badges
- **Welcome banner**: Personalized greeting with user avatar
- **Quick prompts**: Pre-filled common legal questions
- **Topic cards**: Visual grid of legal areas (Tenant rights, Consumer, Schemes, RTI)

## 🔗 API Reference

### `/query` (POST)
```json
{
  "query": "My landlord did not return deposit",
  "engine": "tfidf",
  "top_k": 4
}
```
Returns: `{ answer, sources: [{title, category, source, score}] }`

### `/documents` (GET/POST)
Manage knowledge base documents

### `/history` (GET)
Retrieve query history (limit=20)

## 💡 Example Usage

```
User: "Main tenant hoon, mera landlord ne 6 mahine se deposit nahi diya"

NyayaSetu:
✅ Answer: "In India, deposits must be returned within 30 days..."
📄 Source: "Tenant Rights - Security Deposit"
⚖️ Citation: Indian rental law Section 2
📝 Suggested: Draft deposit refund letter
📅 Reminder: Add 60-day response deadline
```

## 🔒 Privacy

- Session-only storage (localStorage)
- No API logging of personal details
- Optional anonymous mode
- Auto-delete uploaded files after session
- Password hashing (demo: SHA256, production: Argon2)
- HTTPS recommended for production

## 📊 Deployment

**Frontend (Vercel):**
```bash
cd frontend && npm run build && vercel deploy dist/
```

**Backend (Railway/Render):**
```bash
git push  # Auto-deploys with requirements.txt
```

## 📝 Example Queries

- Main tenant hoon, mera landlord deposit nahi de raha
- Consumer refund kaise mangaun?
- PM-Kisan kaise apply karun?
- Ayushman Bharat ke liye eligibility kaise check karun?
- Mujhe rental agreement mein kaunse clause dekh lene chahiye?
- RTI application kaise file karun?

## 🎓 Legal Data Included

- Tenant Rights & Security Deposits
- Consumer Protection & Refunds
- Government Schemes (PM-Kisan, Ayushman Bharat)
- Right to Information (RTI) Act
- Sample notices and complaint templates

## 🚧 Future Roadmap

- [ ] Hindi/Hinglish voice input
- [ ] OCR for scanned PDFs
- [ ] Email reminders
- [ ] Lawyer consultation booking
- [ ] Mobile app (React Native)
- [ ] WhatsApp chatbot
- [ ] Advanced case comparison

## 📞 Support

- Frontend: http://localhost:5173 (dev)
- API Docs: http://127.0.0.1:8000/docs
- Demo Login: test@example.com / password123

**NyayaSetu** = न्याय (Rights) + सेतु (Bridge) → "Bridge to Justice"

---
**Last Updated:** August 27, 2026
