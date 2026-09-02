import { useState } from 'react'
import { ArrowRight, Bell, BookOpen, BriefcaseBusiness, CheckCircle2, ChevronRight, ClipboardList, FileText, Globe2, Home, LockKeyhole, LogOut, Menu, Search, ShieldCheck, Sparkles, UserRound } from 'lucide-react'
import './index.css'

const API_BASE = 'http://127.0.0.1:8000'

const topics = [
  ['Tenant rights', 'Deposits, notices and rent disputes', Home, 'mint'],
  ['Consumer protection', 'Refunds, defective goods and complaints', ShieldCheck, 'gold'],
  ['Government schemes', 'Eligibility, benefits and documents', Globe2, 'blue'],
  ['RTI & public services', 'Information requests and timelines', FileText, 'rose'],
]
const prompts = ['My landlord has not returned my deposit', 'How do I apply for PM-Kisan?', 'I received a defective product']

async function askLexBackend(query) {
  const response = await fetch(`${API_BASE}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, engine: 'tfidf', top_k: 4 }),
  })

  const payload = await response.json()
  if (!response.ok) {
    throw new Error(payload.detail || 'Unable to fetch answer')
  }

  return payload
}

function Auth({ onLogin }) {
  const [mode, setMode] = useState('login')

  return (
    <main className="auth-page">
      <div className="auth-art">
        <div className="seal">⚖</div>
        <p className="kicker">Government legal access</p>
        <h1>Know your rights.<br /><em>Act with clarity.</em></h1>
        <p className="auth-copy">Trusted, plain-language guidance for everyday legal and public-service questions.</p>
        <div className="trust-row"><ShieldCheck size={17} /> Source-grounded answers <span>•</span> Private by design</div>
        <div className="art-grid">
          <div><strong>01</strong><span>Ask naturally</span></div>
          <div><strong>02</strong><span>Understand simply</span></div>
          <div><strong>03</strong><span>Take the next step</span></div>
        </div>
      </div>

      <section className="auth-card">
        <div className="brand"><div className="brand-mark">⚖</div><span>NyayaSetu</span></div>
        <div className="auth-heading">
          <p className="kicker">Welcome to your legal desk</p>
          <h2>{mode === 'login' ? 'Sign in to continue' : 'Create your account'}</h2>
          <p>Save cases, drafts and your search history in one secure workspace.</p>
        </div>
        <div className="segmented">
          <button className={mode === 'login' ? 'active' : ''} onClick={() => setMode('login')}>Log in</button>
          <button className={mode === 'signup' ? 'active' : ''} onClick={() => setMode('signup')}>Sign up</button>
        </div>
        {mode === 'signup' && <label>Full name<input placeholder="Your name" /></label>}
        <label>Email address<input type="email" placeholder="you@example.com" /></label>
        <label>Password<input type="password" placeholder="At least 8 characters" /></label>
        <div className="form-foot">
          <label className="check"><input type="checkbox" /> Remember me</label>
          <a href="#help">Forgot password?</a>
        </div>
        <button className="primary full" onClick={onLogin}>{mode === 'login' ? 'Enter my workspace' : 'Create account'} <ArrowRight size={17} /></button>
        <p className="fine-print">By continuing, you agree to our Terms and Privacy Policy.</p>
      </section>
    </main>
  )
}

function Sidebar({ active, setActive, onLogout }) {
  const nav = [['Overview', Home], ['Ask Lex', Sparkles], ['My cases', BriefcaseBusiness], ['Documents', FileText], ['Drafts', ClipboardList], ['Reminders', Bell]]

  return (
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">⚖</div><span>NyayaSetu</span></div>
      <div className="official"><span className="dot" /> Citizen legal desk</div>
      <nav>{nav.map(([name, Icon]) => (
        <button key={name} className={active === name ? 'nav-active' : ''} onClick={() => setActive(name)}>
          <Icon size={18} />{name}{name === 'Reminders' && <b>2</b>}
        </button>
      ))}</nav>
      <div className="sidebar-bottom">
        <button onClick={() => setActive('Profile')}><UserRound size={18} />Profile & security</button>
        <button onClick={onLogout}><LogOut size={18} />Log out</button>
        <div className="profile-mini">
          <div className="avatar">AS</div>
          <div><strong>Arjun Sharma</strong><small>Verified account</small></div>
        </div>
      </div>
    </aside>
  )
}

function Overview({ setActive, setQuery, query }) {
  return (
    <div className="content">
      <header className="topbar">
        <button className="mobile-menu"><Menu size={20} /></button>
        <div>
          <p className="kicker">Thursday, 27 August 2026</p>
          <h2>Good morning, Arjun.</h2>
        </div>
        <div className="top-actions">
          <button className="icon-button"><Bell size={19} /><i /></button>
          <button className="user-pill"><span className="avatar">AS</span><span>Arjun Sharma</span><ChevronRight size={15} /></button>
        </div>
      </header>

      <section className="welcome-banner">
        <div>
          <p className="kicker">Your personal legal desk</p>
          <h1>What can we help you<br /><em>understand today?</em></h1>
          <p>Describe your situation in plain language. We'll find relevant sources, explain your options and help you prepare your next step.</p>
        </div>
        <div className="banner-seal">⚖</div>
      </section>

      <section className="search-box">
        <Search size={21} />
        <input value={query} onChange={e => setQuery(e.target.value)} onKeyDown={e => e.key === 'Enter' && setActive('Ask Lex')} placeholder="Ask a legal or government-scheme question..." />
        <button onClick={() => setActive('Ask Lex')}>Ask Lex <ArrowRight size={16} /></button>
      </section>

      <div className="prompt-row">
        {prompts.map(prompt => (
          <button key={prompt} onClick={() => { setQuery(prompt); setActive('Ask Lex') }}>
            {prompt}<ArrowRight size={14} />
          </button>
        ))}
      </div>

      <div className="section-heading">
        <div><p className="kicker">Explore support</p><h3>Start with a topic</h3></div>
        <button className="text-button" onClick={() => setActive('Ask Lex')}>View all <ArrowRight size={15} /></button>
      </div>

      <div className="topic-grid">
        {topics.map(([title, desc, Icon, tone]) => (
          <button className="topic-card" key={title} onClick={() => { setQuery(title); setActive('Ask Lex') }}>
            <div className={`topic-icon ${tone}`}><Icon size={21} /></div>
            <div><h4>{title}</h4><p>{desc}</p></div>
            <ChevronRight size={18} />
          </button>
        ))}
      </div>

      <div className="lower-grid">
        <section className="panel">
          <div className="panel-title">
            <div><p className="kicker">Keep moving</p><h3>Your workspace</h3></div>
            <button className="text-button" onClick={() => setActive('Ask Lex')}>Open cases <ArrowRight size={15} /></button>
          </div>
          <div className="mini-stat-row">
            <div className="mini-stat"><strong>03</strong><span>Open cases</span></div>
            <div className="mini-stat"><strong>07</strong><span>Saved docs</span></div>
            <div className="mini-stat"><strong>02</strong><span>Upcoming reminders</span></div>
          </div>
        </section>

        <section className="panel">
          <div className="panel-title">
            <div><p className="kicker">Quick links</p><h3>Common actions</h3></div>
          </div>
          <ul className="bullet-list">
            <li>Write a refund complaint</li>
            <li>Check a scheme eligibility</li>
            <li>Prepare a tenant notice</li>
          </ul>
        </section>
      </div>
    </div>
  )
}

function Workspace({ active, setActive, query, setQuery }) {
  const [answer, setAnswer] = useState(false)
  const [sources, setSources] = useState([])
  const [answerText, setAnswerText] = useState('')
  const [followupQuestions, setFollowupQuestions] = useState([])
  const [draft, setDraft] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  const handleSearch = async () => {
    const trimmed = query.trim()
    if (!trimmed) return

    setIsLoading(true)
    setError('')

    try {
      const payload = await askLexBackend(trimmed)
      setAnswerText(payload.answer)
      setSources(payload.sources || [])
      setFollowupQuestions(payload.followup_questions || [])
      setAnswer(true)
    } catch (err) {
      setError(err.message || 'Something went wrong while fetching the answer.')
      setAnswer(false)
    } finally {
      setIsLoading(false)
    }
  }

  const handleFollowupClick = (followupQuestion) => {
    setQuery(followupQuestion)
    // Auto-scroll to search and trigger search
    setTimeout(() => {
      document.querySelector('textarea')?.focus()
    }, 100)
  }

  if (active === 'Ask Lex') {
    return (
      <div className="content">
        <header className="topbar">
          <div><p className="kicker">Source-grounded guidance</p><h2>Ask Lex</h2></div>
          <HelpButton />
        </header>

        <div className="ask-layout">
          <section>
            <div className="ask-intro">
              <Sparkles size={22} />
              <div>
                <h1>Tell us what happened.</h1>
                <p>We'll search your trusted sources and explain the relevant next steps.</p>
              </div>
            </div>

            <textarea value={query} onChange={e => setQuery(e.target.value)} placeholder="Example: My landlord has not returned my security deposit after I moved out..." />

            <div className="ask-controls">
              <select>
                <option>All topics</option>
                <option>Tenant rights</option>
                <option>Consumer protection</option>
                <option>Government schemes</option>
              </select>
              <button className="primary" onClick={handleSearch} disabled={isLoading}>
                {isLoading ? 'Searching...' : 'Search sources'} <Search size={17} />
              </button>
            </div>

            {error && <div className="error-box">{error}</div>}

            {answer && (
              <div className="answer-card">
                <div className="answer-top">
                  <span><CheckCircle2 size={17} /> Grounded response</span>
                  <small>{sources.length} sources found</small>
                </div>
                <h3>Relevant guidance</h3>
                <p>{answerText}</p>
                {sources.map((source, index) => (
                  <div key={`${source.title}-${index}`} className="source-line">
                    <BookOpen size={16} />
                    <span>{source.title}</span>
                    <b>{Math.round((source.score || 0) * 100)}%</b>
                  </div>
                ))}
                <div className="answer-actions">
                  <button onClick={() => setActive('Drafts')}>Create a complaint draft <ArrowRight size={15} /></button>
                  <button>Save to case</button>
                </div>
                <small className="disclaimer">General information, not a substitute for advice from a licensed lawyer.</small>
                
                {followupQuestions && followupQuestions.length > 0 && (
                  <div className="followup-section">
                    <h4>💡 Like a lawyer would ask:</h4>
                    <div className="followup-grid">
                      {followupQuestions.map((q, idx) => (
                        <button
                          key={idx}
                          className="followup-button"
                          onClick={() => handleFollowupClick(q)}
                        >
                          {q}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>

          <aside className="side-note">
            <div className="note-icon"><LockKeyhole size={18} /></div>
            <h3>Your privacy matters</h3>
            <p>Your questions stay in this browser session. We do not use your personal situation to train the model.</p>
            <hr />
            <p className="kicker">Helpful detail</p>
            <p>Include dates, location, a rough timeline, and any paperwork or notices you already have.</p>
          </aside>
        </div>
      </div>
    )
  }

  if (active === 'Drafts') {
    return (
      <div className="content">
        <header className="topbar">
          <div><p className="kicker">Ready-to-edit templates</p><h2>Document drafts</h2></div>
        </header>
        <div className="draft-layout">
          <section className="panel">
            <h3>Choose a document</h3>
            {['Consumer complaint', 'RTI application', 'Deposit refund letter', 'Legal notice outline'].map(item => (
              <button className="draft-option" key={item} onClick={() => setDraft(item)}>
                <div className="topic-icon mint"><FileText size={18} /></div>
                <span><strong>{item}</strong><small>Plain-language first draft</small></span>
                <ChevronRight size={17} />
              </button>
            ))}
          </section>

          <section className="panel draft-preview">
            <p className="kicker">Draft preview</p>
            <h3>{draft || 'Select a template to begin'}</h3>
            <textarea placeholder="Your editable draft will appear here..." value={draft ? `Subject: ${draft}\n\nTo whom it may concern,\n\nI am writing to request help regarding my situation. Please add your facts, dates, documents and desired outcome here.\n\nRegards,\nYour name` : ''} readOnly={!draft} />
            <button className="primary" disabled={!draft}>Download document <ArrowRight size={16} /></button>
          </section>
        </div>
      </div>
    )
  }

  return (
    <div className="content">
      <header className="topbar">
        <div><p className="kicker">Your legal desk</p><h2>{active}</h2></div>
      </header>
      <div className="empty-state panel">
        <div className="empty-icon"><BriefcaseBusiness size={28} /></div>
        <h3>{active === 'Profile' ? 'Profile & security' : `${active} is ready for you`}</h3>
        <p>This workspace keeps your cases, documents, reminders and legal tasks organised in one place.</p>
        <button className="primary" onClick={() => setActive('Ask Lex')}>Start with Ask Lex <ArrowRight size={16} /></button>
      </div>
    </div>
  )
}

function HelpButton() {
  return <div className="top-actions"><button className="icon-button"><BookOpen size={19} /></button></div>
}

function App() {
  const [user, setUser] = useState(false)
  const [active, setActive] = useState('Overview')
  const [query, setQuery] = useState('')

  return user ? (
    <div className="app-shell">
      <Sidebar active={active} setActive={setActive} onLogout={() => setUser(false)} />
      {active === 'Overview' ? <Overview setActive={setActive} setQuery={setQuery} query={query} /> : <Workspace active={active} setActive={setActive} query={query} setQuery={setQuery} />}
    </div>
  ) : (
    <Auth onLogin={() => setUser(true)} />
  )
}

export default App
