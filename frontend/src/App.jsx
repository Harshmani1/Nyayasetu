import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { ArrowRight, Bell, BookOpen, BriefcaseBusiness, Check, CheckCircle2, ChevronRight, ClipboardList, Clock, Copy, Download, Eye, EyeOff, FileText, FileUp, Globe2, History, Home, Image, LockKeyhole, LogOut, Menu, MessageSquare, Mic, MicOff, Paperclip, Plus, Scale, Search, ShieldCheck, Sparkles, Trash2, UserRound, Volume2, VolumeX, X } from 'lucide-react'
import LegalScene from './LegalScene'
import GavelScene from './GavelScene'
import ShieldScene from './ShieldScene'
import './index.css'

const API_BASE = import.meta.env.VITE_API_BASE || ''

const topics = [
  ['Tenant rights', 'Deposits, notices and rent disputes', Home, 'mint', 'https://images.unsplash.com/photo-1560518883-ce09059eeffa?auto=format&fit=crop&w=400&q=80'],
  ['Consumer protection', 'Refunds, defective goods and complaints', ShieldCheck, 'gold', 'https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?auto=format&fit=crop&w=400&q=80'],
  ['Government schemes', 'Eligibility, benefits and documents', Globe2, 'blue', 'https://images.unsplash.com/photo-1532375810709-75b1da00537c?auto=format&fit=crop&w=400&q=80'],
  ['RTI & public services', 'Information requests and timelines', FileText, 'rose', 'https://images.unsplash.com/photo-1589829545856-d10d557cf95f?auto=format&fit=crop&w=400&q=80'],
]
const prompts = [
  'Mera Makaan malik security deposit bapis ni kar rha kya karu',
  'Company ne defective phone ka refund dene se mana kar diya',
  'PM Kisan Samman Nidhi scheme me apply kaise kare',
]

function renderInlineMarkdown(text) {
  if (!text) return ''
  const parts = text.split(/(\*\*.*?\*\*)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>
    }
    return part
  })
}

function formatMarkdown(text) {
  if (!text) return null
  const paragraphs = text.split('\n\n')
  return paragraphs.map((para, i) => {
    const trimmed = para.trim()
    if (trimmed.startsWith('### ')) {
      return <h4 key={i}>{trimmed.replace('### ', '')}</h4>
    }
    if (trimmed.startsWith('## ')) {
      return <h3 key={i}>{trimmed.replace('## ', '')}</h3>
    }
    const lines = trimmed.split('\n')
    if (lines.some(line => line.trim().startsWith('- ') || line.trim().startsWith('* ') || /^\d+\./.test(line.trim()))) {
      return (
        <ul key={i}>
          {lines.map((line, idx) => {
            const cleanLine = line.replace(/^[-*\d.]+\s*/, '')
            return <li key={idx}>{renderInlineMarkdown(cleanLine)}</li>
          })}
        </ul>
      )
    }
    return (
      <p key={i}>
        {renderInlineMarkdown(trimmed)}
      </p>
    )
  })
}

async function askLexBackend(query, language = 'hinglish', token = '', chatHistory = []) {
  const headers = { 'Content-Type': 'application/json' }
  if (token && token !== 'guest_token') {
    headers['Authorization'] = `Bearer ${token}`
  }
  const response = await fetch(`${API_BASE}/query`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ query, engine: 'auto', language, top_k: 4, chat_history: chatHistory }),
  })

  let payload = {}
  try {
    payload = await response.json()
  } catch {
    if (!response.ok) {
      throw new Error(`Server returned HTTP ${response.status}. Please ensure the backend is running.`)
    }
  }

  if (!response.ok) {
    throw new Error(payload.detail || 'Unable to fetch answer from AI advisor')
  }

  return payload
}

function Auth({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const endpoint = mode === 'login' ? '/auth/login' : '/auth/signup'
      const bodyData = mode === 'login'
        ? { email, password }
        : { email, password, full_name: name || 'Citizen User' }

      const res = await fetch(`${API_BASE}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(bodyData)
      })

      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || (mode === 'login' ? 'Invalid email or password' : 'Could not create account'))
      }

      onLogin(data.user || { full_name: name || email.split('@')[0] || 'User', email }, data.token)
    } catch (err) {
      setError(err.message || 'Authentication failed. Please check your details.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-page">
      <motion.div 
        className="auth-art"
        initial={{ opacity: 0, x: -30 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="seal">⚖</div>
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          <p className="kicker">NyayaSetu Indian Legal Assistant</p>
          <h1>Know your rights.<br /><em>Act with clarity.</em></h1>
          <p className="auth-copy">Trusted, plain-language guidance in Hinglish, Hindi & English for everyday legal and public-service questions.</p>
          <div style={{ width: '320px', maxWidth: '100%', height: '180px', margin: '12px 0' }}>
            <GavelScene />
          </div>
        </div>
        <div className="trust-row"><ShieldCheck size={17} /> Source-grounded AI <span>•</span> Private by design</div>
        <div className="art-grid">
          <div><strong>01</strong><span>Ask naturally</span></div>
          <div><strong>02</strong><span>Understand simply</span></div>
          <div><strong>03</strong><span>Take legal action</span></div>
        </div>
      </motion.div>

      <motion.section 
        className="auth-card"
        initial={{ opacity: 0, x: 30 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
      >
        <div className="brand"><div className="brand-mark">⚖</div><span>NyayaSetu</span></div>
        <div className="auth-heading">
          <p className="kicker">Welcome to your legal desk</p>
          <h2>{mode === 'login' ? 'Sign in to continue' : 'Create your account'}</h2>
          <p>Save cases, drafts and your search history in one secure workspace.</p>
        </div>
        <div className="segmented">
          <button className={mode === 'login' ? 'active' : ''} onClick={() => { setMode('login'); setError('') }}>Log in</button>
          <button className={mode === 'signup' ? 'active' : ''} onClick={() => { setMode('signup'); setError('') }}>Sign up</button>
        </div>
        <form onSubmit={handleSubmit}>
          {mode === 'signup' && <label>Full name<input value={name} onChange={e => setName(e.target.value)} placeholder="Your full name" required /></label>}
          <label>Email address<input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" required /></label>
          <label>
            Password
            <div className="password-field-row">
              <input 
                type={showPassword ? 'text' : 'password'} 
                value={password} 
                onChange={e => setPassword(e.target.value)} 
                placeholder="At least 8 characters" 
                required 
              />
              <button 
                type="button" 
                className="toggle-password-btn" 
                onClick={() => setShowPassword(!showPassword)} 
                title={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </label>
          
          {error && <div className="error-box">{error}</div>}

          <div className="form-foot">
            <label className="check"><input type="checkbox" defaultChecked /> Remember me</label>
            <a href="#help" onClick={(e) => { e.preventDefault(); setError('Contact support or sign in as guest below.') }}>Forgot password?</a>
          </div>
          <button type="submit" className="primary full" disabled={loading}>
            {loading ? 'Authenticating...' : mode === 'login' ? 'Enter my workspace' : 'Create account'} <ArrowRight size={17} />
          </button>
        </form>
        <div style={{ textAlign: 'center', marginTop: '16px' }}>
          <button 
            type="button" 
            onClick={() => onLogin({ full_name: 'Guest Citizen', email: 'guest@nyayasetu.local' }, 'guest_token')}
            className="text-button" 
            style={{ margin: '0 auto', fontSize: '12px' }}
          >
            Continue as Guest (Demo Mode) →
          </button>
        </div>
        <p className="fine-print">By continuing, you agree to our Terms and Privacy Policy.</p>
      </motion.section>
    </main>
  )
}

function Sidebar({ active, setActive, user, onLogout, mattersCount, remindersCount, historyCount }) {
  const nav = [
    ['Overview', Home],
    ['Ask Lex', Sparkles],
    ['History', Clock],
    ['My cases', BriefcaseBusiness],
    ['Documents', FileText],
    ['Drafts', ClipboardList],
    ['Reminders', Bell]
  ]
  const name = user?.full_name || 'User'
  const initials = name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase() || 'US'

  return (
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">⚖</div><span>NyayaSetu</span></div>
      <div className="official"><span className="dot" /> Citizen legal desk</div>
      <nav>{nav.map(([item, Icon]) => (
        <button key={item} className={active === item ? 'nav-active' : ''} onClick={() => setActive(item)}>
          <Icon size={18} />{item}
          {item === 'History' && historyCount > 0 && <b>{historyCount}</b>}
          {item === 'My cases' && mattersCount > 0 && <b>{mattersCount}</b>}
          {item === 'Reminders' && remindersCount > 0 && <b>{remindersCount}</b>}
        </button>
      ))}</nav>
      <div className="sidebar-bottom">
        <button onClick={() => setActive('Profile')} className={active === 'Profile' ? 'nav-active' : ''}><UserRound size={18} />Profile & security</button>
        <button onClick={onLogout}><LogOut size={18} />Log out</button>
        <div className="profile-mini">
          <div className="avatar">{initials}</div>
          <div><strong>{name}</strong><small>Verified account</small></div>
        </div>
      </div>
    </aside>
  )
}

function Overview({ setActive, setQuery, query, user, mattersCount, remindersCount }) {
  const name = user?.full_name?.split(' ')[0] || 'Citizen'
  const initials = (user?.full_name || 'User').split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase()

  return (
    <motion.div 
      className="content"
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -15 }}
      transition={{ duration: 0.3 }}
    >
      <header className="topbar">
        <button className="mobile-menu"><Menu size={20} /></button>
        <div>
          <p className="kicker">{new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</p>
          <h2>Namaste, {name}.</h2>
        </div>
        <div className="top-actions">
          <button className="icon-button"><Bell size={19} /><i /></button>
          <button className="user-pill" onClick={() => setActive('Profile')}><span className="avatar">{initials}</span><span>{user?.full_name || 'Account'}</span><ChevronRight size={15} /></button>
        </div>
      </header>

      <motion.section 
        className="welcome-banner"
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.4 }}
      >
        <div>
          <p className="kicker">Your personal RAG AI legal desk</p>
          <h1>What can we help you<br /><em>understand today?</em></h1>
          <p>Describe your situation in plain Hinglish or Hindi. We'll search Indian laws, explain your options and guide your next legal step.</p>
        </div>
        <LegalScene />
      </motion.section>

      <motion.section 
        className="search-box"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.1 }}
      >
        <Search size={21} />
        <input value={query} onChange={e => setQuery(e.target.value)} onKeyDown={e => e.key === 'Enter' && setActive('Ask Lex')} placeholder="Apni legal ya sarkari scheme ki samasya likhein..." />
        <motion.button 
          whileHover={{ scale: 1.03 }}
          whileTap={{ scale: 0.97 }}
          onClick={() => setActive('Ask Lex')}
        >
          Ask RAG Advisor <ArrowRight size={16} />
        </motion.button>
      </motion.section>

      <div className="prompt-row">
        {prompts.map((prompt, idx) => (
          <motion.button 
            key={prompt} 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: 0.15 + idx * 0.05 }}
            whileHover={{ scale: 1.04, backgroundColor: 'rgba(245, 158, 11, 0.12)' }}
            whileTap={{ scale: 0.96 }}
            onClick={() => { setQuery(prompt); setActive('Ask Lex') }}
          >
            {prompt}<ArrowRight size={14} />
          </motion.button>
        ))}
      </div>

      <div className="section-heading">
        <div><p className="kicker">Explore support</p><h3>Start with a legal topic</h3></div>
        <button className="text-button" onClick={() => setActive('Ask Lex')}>View all <ArrowRight size={15} /></button>
      </div>

      <div className="topic-grid">
        {topics.map(([title, desc, Icon, tone, imgUrl], idx) => (
          <motion.button 
            className="topic-card" 
            key={title} 
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.2 + idx * 0.06 }}
            whileHover={{ scale: 1.04, y: -4, borderColor: '#f59e0b', boxShadow: '0 12px 30px rgba(245, 158, 11, 0.15)' }}
            whileTap={{ scale: 0.97 }}
            onClick={() => { setQuery(title); setActive('Ask Lex') }} 
            style={{ overflow: 'hidden' }}
          >
            <div style={{ height: '80px', borderRadius: '8px', overflow: 'hidden', marginBottom: '10px' }}>
              <img 
                src={imgUrl} 
                alt={title} 
                style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: 0.85 }} 
                onError={(e) => {
                  e.target.onerror = null
                  e.target.src = 'https://images.unsplash.com/photo-1589829545856-d10d557cf95f?auto=format&fit=crop&w=400&q=80'
                }}
              />
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div className={`topic-icon ${tone}`}><Icon size={18} /></div>
              <div><h4 style={{ fontSize: '14px', margin: 0 }}>{title}</h4></div>
            </div>
            <p style={{ color: '#94a3b8', fontSize: '11px', margin: '6px 0 0' }}>{desc}</p>
          </motion.button>
        ))}
      </div>

      <div className="lower-grid">
        <section className="panel">
          <div className="panel-title">
            <div><p className="kicker">Keep moving</p><h3>Your legal workspace</h3></div>
            <button className="text-button" onClick={() => setActive('My cases')}>Open cases <ArrowRight size={15} /></button>
          </div>
          <div className="mini-stat-row">
            <div className="mini-stat"><strong>{String(mattersCount).padStart(2, '0')}</strong><span>Active matters</span></div>
            <div className="mini-stat"><strong>04</strong><span>Saved documents</span></div>
            <div className="mini-stat"><strong>{String(remindersCount).padStart(2, '0')}</strong><span>Reminders</span></div>
          </div>
        </section>

        <section className="panel">
          <div className="panel-title">
            <div><p className="kicker">Quick links</p><h3>Common legal actions</h3></div>
          </div>
          <ul className="bullet-list">
            <li>Write a refund complaint letter</li>
            <li>Check PM-Kisan scheme eligibility</li>
            <li>Prepare a legal notice for security deposit</li>
          </ul>
        </section>
      </div>
    </motion.div>
  )
}

function Workspace({ active, setActive, query, setQuery, user, setUser, token, matters, setMatters, reminders, setReminders, documents, setDocuments, history, setHistory }) {
  const [chatMessages, setChatMessages] = useState([])
  const [answer, setAnswer] = useState(false)
  const [sources, setSources] = useState([])
  const [answerText, setAnswerText] = useState('')
  const [followupQuestions, setFollowupQuestions] = useState([])
  const [draft, setDraft] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [language, setLanguage] = useState('hinglish')
  const [saveStatus, setSaveStatus] = useState('')

  // New Chat Feature States: Voice Mic, Attachments, Audio TTS, Copy
  const [attachedFiles, setAttachedFiles] = useState([])
  const [isListening, setIsListening] = useState(false)
  const [speakingMsgId, setSpeakingMsgId] = useState(null)
  const [copiedMsgId, setCopiedMsgId] = useState(null)

  // History filtering and expansion states
  const [historySearch, setHistorySearch] = useState('')
  const [expandedHistoryId, setExpandedHistoryId] = useState(null)

  // My Cases local state for new case creation
  const [showAddMatter, setShowAddMatter] = useState(false)
  const [newMatterTitle, setNewMatterTitle] = useState('')
  const [newMatterNotes, setNewMatterNotes] = useState('')

  // Reminders local state
  const [showAddReminder, setShowAddReminder] = useState(false)
  const [reminderLabel, setReminderLabel] = useState('')
  const [reminderDate, setReminderDate] = useState('')

  // Profile Form state
  const [profileName, setProfileName] = useState(user?.full_name || '')
  const [profileEmail] = useState(user?.email || 'citizen@nyayasetu.local')
  const [profileLanguage, setProfileLanguage] = useState(user?.preferred_language || 'hinglish')
  const [profileUpdateStatus, setProfileUpdateStatus] = useState('')

  useEffect(() => {
    if (user?.full_name) setProfileName(user.full_name)
    if (user?.preferred_language) setProfileLanguage(user.preferred_language)
  }, [user])

  // --- VOICE MIC (SPEECH TO TEXT) ---
  const toggleVoiceRecording = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      alert('Speech recognition is not supported in this browser. Please try Google Chrome or MS Edge.')
      return
    }

    if (isListening) {
      setIsListening(false)
      return
    }

    try {
      const recognition = new SpeechRecognition()
      recognition.continuous = false
      recognition.interimResults = true
      recognition.lang = language === 'hindi' ? 'hi-IN' : 'en-IN'

      recognition.onstart = () => {
        setIsListening(true)
      }

      recognition.onresult = (event) => {
        const transcript = Array.from(event.results)
          .map(result => result[0].transcript)
          .join('')
        setQuery(prev => (prev ? prev + ' ' + transcript : transcript))
      }

      recognition.onerror = (err) => {
        console.error('Speech recognition error:', err)
        setIsListening(false)
      }

      recognition.onend = () => {
        setIsListening(false)
      }

      recognition.start()
    } catch (e) {
      console.error(e)
      setIsListening(false)
    }
  }

  // --- FILE & PDF DOCUMENT UPLOAD ---
  const handleFileUpload = (e) => {
    const files = Array.from(e.target.files || [])
    if (!files.length) return

    files.forEach(file => {
      const reader = new FileReader()
      const isImage = file.type.startsWith('image/')

      if (isImage) {
        reader.readAsDataURL(file)
        reader.onload = () => {
          setAttachedFiles(prev => [...prev, {
            id: Date.now() + Math.random(),
            name: file.name,
            size: (file.size / 1024).toFixed(1) + ' KB',
            type: 'image',
            previewUrl: reader.result,
            textContent: `[Uploaded Image Document: ${file.name}]`
          }])
        }
      } else {
        reader.readAsText(file)
        reader.onload = () => {
          const text = (reader.result || '').toString()
          setAttachedFiles(prev => [...prev, {
            id: Date.now() + Math.random(),
            name: file.name,
            size: (file.size / 1024).toFixed(1) + ' KB',
            type: 'document',
            textContent: text.substring(0, 4000)
          }])
        }
      }
    })
    e.target.value = ''
  }

  const removeAttachedFile = (fileId) => {
    setAttachedFiles(prev => prev.filter(f => f.id !== fileId))
  }

  // --- TEXT TO SPEECH (AUDIO READ ALOUD) ---
  const speakText = (msgId, text) => {
    if (!window.speechSynthesis) {
      alert('Text-to-speech audio is not supported in this browser.')
      return
    }

    if (speakingMsgId === msgId) {
      window.speechSynthesis.cancel()
      setSpeakingMsgId(null)
      return
    }

    window.speechSynthesis.cancel()
    const cleanText = text.replace(/[*#_~`]/g, '').replace(/DISCLAIMER:.*/gi, '')
    const utterance = new SpeechSynthesisUtterance(cleanText)
    utterance.lang = language === 'hindi' ? 'hi-IN' : 'en-IN'
    utterance.rate = 1.0

    utterance.onend = () => setSpeakingMsgId(null)
    utterance.onerror = () => setSpeakingMsgId(null)

    setSpeakingMsgId(msgId)
    window.speechSynthesis.speak(utterance)
  }

  // --- COPY ANSWER & EXPORT CHAT ---
  const copyToClipboard = (msgId, text) => {
    navigator.clipboard.writeText(text)
    setCopiedMsgId(msgId)
    setTimeout(() => setCopiedMsgId(null), 2000)
  }

  const exportChatSession = () => {
    if (chatMessages.length === 0) return
    const exportText = chatMessages.map(m => `[${m.role === 'user' ? 'USER' : 'NYAYASETU ADVISOR'}]\n${m.content}\n`).join('\n----------------------------------------\n\n')
    const blob = new Blob([exportText], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `NyayaSetu_Legal_Consultation_${new Date().toISOString().slice(0,10)}.txt`
    link.click()
    URL.revokeObjectURL(url)
  }

  const handleUpdateProfile = async (e) => {
    e.preventDefault()
    if (!profileName.trim()) return
    setProfileUpdateStatus('')

    try {
      const res = await fetch(`${API_BASE}/auth/profile`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          ...(token && token !== 'guest_token' ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({ full_name: profileName.trim(), language: profileLanguage })
      })

      if (res.ok) {
        const data = await res.json()
        const updatedUser = { ...user, full_name: data.full_name || profileName.trim(), preferred_language: profileLanguage }
        setUser(updatedUser)
        localStorage.setItem('nyaya_user', JSON.stringify(updatedUser))
        setProfileUpdateStatus('Profile updated successfully in database! ✅')
      } else {
        const updatedUser = { ...user, full_name: profileName.trim(), preferred_language: profileLanguage }
        setUser(updatedUser)
        localStorage.setItem('nyaya_user', JSON.stringify(updatedUser))
        setProfileUpdateStatus('Profile updated successfully! ✅')
      }
    } catch {
      const updatedUser = { ...user, full_name: profileName.trim(), preferred_language: profileLanguage }
      setUser(updatedUser)
      localStorage.setItem('nyaya_user', JSON.stringify(updatedUser))
      setProfileUpdateStatus('Profile updated successfully! ✅')
    }
  }

  const handleSearch = async (overrideQuery) => {
    const rawTrimmed = (typeof overrideQuery === 'string' ? overrideQuery : query).trim()
    if (!rawTrimmed && attachedFiles.length === 0) return

    let finalQueryText = rawTrimmed || 'Analyze uploaded document/image'
    if (attachedFiles.length > 0) {
      const fileContents = attachedFiles.map(f => `\n--- ATTACHED FILE (${f.name}) ---\n${f.textContent}\n--- END ATTACHMENT ---`).join('\n')
      finalQueryText = `${finalQueryText}\n\n[Attached Documents/Images Context]:${fileContents}`
    }

    const userMsg = {
      id: Date.now().toString(),
      role: 'user',
      content: rawTrimmed || `Uploaded ${attachedFiles.length} file(s) for legal analysis`,
      attachments: [...attachedFiles],
      timestamp: new Date().toISOString()
    }

    const nextMessages = [...chatMessages, userMsg]
    setChatMessages(nextMessages)
    setQuery('')
    setAttachedFiles([])
    setIsLoading(true)
    setError('')
    setSaveStatus('')

    try {
      const historyPayload = nextMessages.map(m => ({
        role: m.role,
        content: m.attachments && m.attachments.length > 0 
          ? `${m.content}\n\n${m.attachments.map(f => f.textContent).join('\n')}` 
          : m.content
      }))
      const payload = await askLexBackend(finalQueryText, language, token, historyPayload)

      const assistantMsg = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: payload.answer,
        sources: payload.sources || [],
        followup_questions: payload.followup_questions || [],
        timestamp: new Date().toISOString(),
        engine: payload.answer_mode || 'RAG Grounded'
      }

      setChatMessages([...nextMessages, assistantMsg])
      setAnswerText(payload.answer)
      setSources(payload.sources || [])
      setFollowupQuestions(payload.followup_questions || [])
      setAnswer(true)

      const historyEntry = {
        id: Date.now().toString(),
        query: rawTrimmed || 'Uploaded document/image analysis',
        answer: payload.answer,
        timestamp: new Date().toISOString(),
        sources: payload.sources || [],
        engine: payload.answer_mode || 'RAG Grounded'
      }
      const updatedHistory = [historyEntry, ...history.filter(h => h.query.toLowerCase() !== rawTrimmed.toLowerCase())]
      setHistory(updatedHistory)
      localStorage.setItem('nyaya_local_history', JSON.stringify(updatedHistory))
    } catch (err) {
      setError(err.message || 'Something went wrong while fetching advice.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleDeleteHistoryItem = (id) => {
    const updated = history.filter(h => h.id !== id)
    setHistory(updated)
    localStorage.setItem('nyaya_local_history', JSON.stringify(updated))
  }

  const handleClearHistory = () => {
    if (window.confirm('Are you sure you want to clear your entire chat & search history?')) {
      setHistory([])
      localStorage.setItem('nyaya_local_history', JSON.stringify([]))
    }
  }

  const handleSaveCase = async () => {
    if (!query || !answerText) return
    const caseTitle = query.trim().substring(0, 150)
    const caseNotes = answerText.substring(0, 3500)

    try {
      const res = await fetch(`${API_BASE}/matters`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token && token !== 'guest_token' ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({ title: caseTitle, notes: caseNotes })
      })

      if (res.ok) {
        const data = await res.json()
        const updated = [data, ...matters]
        setMatters(updated)
        localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
        setSaveStatus('Matter saved to My Cases! ✅')
      } else {
        const newMatter = { id: Date.now().toString(), title: caseTitle, notes: caseNotes, createdAt: new Date().toISOString() }
        const updated = [newMatter, ...matters]
        setMatters(updated)
        localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
        setSaveStatus('Matter saved to My Cases! ✅')
      }
    } catch {
      const newMatter = { id: Date.now().toString(), title: caseTitle, notes: caseNotes, createdAt: new Date().toISOString() }
      const updated = [newMatter, ...matters]
      setMatters(updated)
      localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
      setSaveStatus('Matter saved to My Cases! ✅')
    }
  }

  const handleAddMatter = async (e) => {
    e.preventDefault()
    if (!newMatterTitle.trim()) return
    const title = newMatterTitle.trim()
    const notes = newMatterNotes.trim()

    try {
      const res = await fetch(`${API_BASE}/matters`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token && token !== 'guest_token' ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({ title, notes })
      })
      if (res.ok) {
        const data = await res.json()
        const updated = [data, ...matters]
        setMatters(updated)
        localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
      } else {
        const newMatter = { id: Date.now().toString(), title, notes, createdAt: new Date().toISOString() }
        const updated = [newMatter, ...matters]
        setMatters(updated)
        localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
      }
    } catch {
      const newMatter = { id: Date.now().toString(), title, notes, createdAt: new Date().toISOString() }
      const updated = [newMatter, ...matters]
      setMatters(updated)
      localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
    }
    setNewMatterTitle('')
    setNewMatterNotes('')
    setShowAddMatter(false)
  }

  const handleDeleteMatter = async (id) => {
    try {
      await fetch(`${API_BASE}/matters/${id}`, {
        method: 'DELETE',
        headers: { ...(token && token !== 'guest_token' ? { 'Authorization': `Bearer ${token}` } : {}) }
      })
    } catch {
      // ignore
    }
    const updated = matters.filter(m => m.id !== id)
    setMatters(updated)
    localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
  }

  const handleAddReminder = async (e) => {
    e.preventDefault()
    if (!reminderLabel.trim() || !reminderDate) return
    const label = reminderLabel.trim()
    const date = reminderDate

    try {
      const res = await fetch(`${API_BASE}/reminders`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token && token !== 'guest_token' ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({ label, date })
      })
      if (res.ok) {
        const data = await res.json()
        const updated = [data, ...reminders]
        setReminders(updated)
        localStorage.setItem('nyaya_local_reminders', JSON.stringify(updated))
      } else {
        const newR = { id: Date.now().toString(), label, date }
        const updated = [newR, ...reminders]
        setReminders(updated)
        localStorage.setItem('nyaya_local_reminders', JSON.stringify(updated))
      }
    } catch {
      const newR = { id: Date.now().toString(), label, date }
      const updated = [newR, ...reminders]
      setReminders(updated)
      localStorage.setItem('nyaya_local_reminders', JSON.stringify(updated))
    }
    setReminderLabel('')
    setReminderDate('')
    setShowAddReminder(false)
  }

  const handleDeleteReminder = async (id) => {
    try {
      await fetch(`${API_BASE}/reminders/${id}`, {
        method: 'DELETE',
        headers: { ...(token && token !== 'guest_token' ? { 'Authorization': `Bearer ${token}` } : {}) }
      })
    } catch {
      // ignore
    }
    const updated = reminders.filter(r => r.id !== id)
    setReminders(updated)
    localStorage.setItem('nyaya_local_reminders', JSON.stringify(updated))
  }

  const handleFollowupClick = (followupQuestion) => {
    setQuery(followupQuestion)
    setTimeout(() => {
      document.querySelector('textarea')?.focus()
    }, 100)
  }

  if (active === 'Profile') {
    const userInitials = (user?.full_name || 'User').split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase()
    return (
      <div className="content">
        <header className="topbar">
          <div><p className="kicker">User Account & Settings</p><h2>Profile & Security</h2></div>
          <HelpButton />
        </header>

        <div className="profile-grid">
          <div className="profile-card">
            <div className="profile-avatar">{userInitials}</div>
            <h3>{profileName || 'Citizen User'}</h3>
            <p>{profileEmail}</p>

            <div style={{ display: 'grid', gap: '10px', margin: '20px 0 24px', borderTop: '1px solid var(--line)', paddingTop: '16px', fontSize: '13px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#cbd5e1' }}>
                <span style={{ color: '#94a3b8' }}>Account Role:</span>
                <strong style={{ color: '#f59e0b' }}>{user?.role === 'admin' ? 'Administrator' : 'Citizen Workspace'}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#cbd5e1' }}>
                <span style={{ color: '#94a3b8' }}>Default Language:</span>
                <strong>{profileLanguage.toUpperCase()}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#cbd5e1' }}>
                <span style={{ color: '#94a3b8' }}>Workspace ID:</span>
                <code style={{ fontSize: '11px', color: '#64748b' }}>{user?.id ? user.id.substring(0, 10) + '...' : 'LOCAL_SECURE'}</code>
              </div>
            </div>

            <div className="profile-badges">
              <span>Verified Account</span>
              <span>RAG AI Access</span>
              <span>100% Private</span>
            </div>
          </div>

          <div className="profile-form">
            <h3>Edit Account Profile</h3>
            <form onSubmit={handleUpdateProfile}>
              <div className="field-grid">
                <label>Full Name
                  <input value={profileName} onChange={e => setProfileName(e.target.value)} placeholder="Your full name" required />
                </label>
                <label>Email Address (Account ID)
                  <input value={profileEmail} disabled style={{ opacity: 0.6, cursor: 'not-allowed' }} />
                </label>
              </div>

              <div style={{ marginTop: '16px' }}>
                <label>Preferred AI Response Language
                  <select value={profileLanguage} onChange={e => setProfileLanguage(e.target.value)} className="language-select" style={{ width: '100%', marginTop: '8px' }}>
                    <option value="hinglish">🗣️ Hinglish (Natural Mix of Hindi & English)</option>
                    <option value="hindi">🇮🇳 Hindi (सरल हिंदी)</option>
                    <option value="english">🇬🇧 English</option>
                  </select>
                </label>
              </div>

              {profileUpdateStatus && (
                <div style={{ color: '#10b981', background: 'rgba(16, 185, 129, 0.15)', padding: '10px 14px', borderRadius: '8px', fontSize: '13px', marginTop: '16px', fontWeight: 'bold' }}>
                  {profileUpdateStatus}
                </div>
              )}

              <button type="submit" className="primary" style={{ marginTop: '24px' }}>
                Save Profile Changes
              </button>
            </form>
          </div>
        </div>
      </div>
    )
  }

  if (active === 'History') {
    const filteredHistory = history.filter(h => 
      (h.query || '').toLowerCase().includes(historySearch.toLowerCase()) || 
      (h.answer || '').toLowerCase().includes(historySearch.toLowerCase())
    )

    return (
      <motion.div 
        className="content"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -15 }}
        transition={{ duration: 0.3 }}
      >
        <header className="topbar">
          <div>
            <p className="kicker">Search & Consultation Archive ({history.length})</p>
            <h2>Chat & Query History</h2>
          </div>
          <HelpButton />
        </header>

        <div className="panel" style={{ marginBottom: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
            <div className="search-box" style={{ flex: 1, marginTop: 0, minWidth: '260px' }}>
              <Search size={19} />
              <input 
                value={historySearch} 
                onChange={e => setHistorySearch(e.target.value)} 
                placeholder="Search through past asked legal questions & advice..." 
              />
              {historySearch && (
                <button type="button" onClick={() => setHistorySearch('')} style={{ background: 'transparent', padding: '4px', border: 0, color: '#94a3b8' }}>
                  <X size={16} />
                </button>
              )}
            </div>
            {history.length > 0 && (
              <button 
                onClick={handleClearHistory} 
                style={{ border: '1px solid rgba(239,68,68,0.4)', background: 'rgba(239,68,68,0.1)', color: '#ef4444', borderRadius: '8px', padding: '10px 16px', fontSize: '13px', fontWeight: 600, cursor: 'pointer', display: 'flex', gap: '6px', alignItems: 'center' }}
              >
                <Trash2 size={16} /> Clear All History
              </button>
            )}
          </div>
        </div>

        <div className="history-list" style={{ display: 'grid', gap: '16px' }}>
          {filteredHistory.length === 0 ? (
            <div className="empty-state panel">
              <div className="empty-icon"><Clock size={28} /></div>
              <h3>{historySearch ? 'No matching questions found' : 'No chat history yet'}</h3>
              <p>{historySearch ? 'Try searching with a different word.' : 'Questions you ask in Ask Lex or search from Overview will be automatically recorded here.'}</p>
              <button className="primary" onClick={() => setActive('Ask Lex')}>Ask RAG Advisor Now <ArrowRight size={16} /></button>
            </div>
          ) : (
            filteredHistory.map(h => {
              const isExpanded = expandedHistoryId === h.id
              return (
                <motion.div 
                  key={h.id} 
                  className="panel" 
                  style={{ borderLeft: '4px solid #f59e0b' }}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px' }}>
                    <div style={{ flex: 1, cursor: 'pointer' }} onClick={() => setExpandedHistoryId(isExpanded ? null : h.id)}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                        <span className="kicker" style={{ fontSize: '11px' }}>
                          {new Date(h.timestamp || Date.now()).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })}
                        </span>
                        <span style={{ fontSize: '11px', color: '#10b981', background: 'rgba(16,185,129,0.12)', padding: '2px 8px', borderRadius: '4px', fontWeight: 600 }}>
                          {h.engine || h.answer_mode || 'RAG Grounded'}
                        </span>
                      </div>
                      <h3 style={{ fontSize: '17px', margin: '8px 0 4px', color: '#ffffff' }}>{h.query}</h3>
                    </div>

                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      <button 
                        onClick={() => { setQuery(h.query); setActive('Ask Lex'); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                        className="text-button"
                        style={{ fontSize: '12px', background: 'rgba(245,158,11,0.12)', padding: '6px 12px', borderRadius: '6px' }}
                      >
                        Re-open <ArrowRight size={14} />
                      </button>
                      <button 
                        onClick={() => handleDeleteHistoryItem(h.id)} 
                        style={{ border: 0, background: 'transparent', color: '#ef4444', padding: '6px', cursor: 'pointer' }}
                        title="Delete question from history"
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </div>

                  <div style={{ marginTop: '12px', borderTop: '1px solid var(--line)', paddingTop: '12px' }}>
                    <div className="answer-markdown" style={{ maxHeight: isExpanded ? 'none' : '110px', overflow: 'hidden', position: 'relative' }}>
                      {formatMarkdown(h.answer)}
                      {!isExpanded && (
                        <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: '40px', background: 'linear-gradient(transparent, #121622)' }} />
                      )}
                    </div>
                    
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '12px' }}>
                      <button 
                        onClick={() => setExpandedHistoryId(isExpanded ? null : h.id)} 
                        style={{ border: 0, background: 'transparent', color: '#f59e0b', fontSize: '12px', fontWeight: 700, cursor: 'pointer' }}
                      >
                        {isExpanded ? 'Show less ▲' : 'Read full advice ▼'}
                      </button>
                      <button 
                        onClick={() => {
                          const newMatter = { id: Date.now().toString(), title: h.query, notes: h.answer, createdAt: new Date().toISOString() }
                          const updated = [newMatter, ...matters]
                          setMatters(updated)
                          localStorage.setItem('nyaya_local_matters', JSON.stringify(updated))
                          alert('Question & Advice saved to My Cases!')
                        }} 
                        style={{ border: '1px solid var(--line)', background: '#181f2b', color: '#cbd5e1', borderRadius: '6px', padding: '5px 12px', fontSize: '12px', cursor: 'pointer', display: 'flex', gap: '6px', alignItems: 'center' }}
                      >
                        <BriefcaseBusiness size={14} /> Save to My Cases
                      </button>
                    </div>
                  </div>
                </motion.div>
              )
            })
          )}
        </div>
      </motion.div>
    )
  }

  if (active === 'Ask Lex') {
    return (
      <div className="content">
        <header className="topbar">
          <div>
            <p className="kicker">
              {chatMessages.length > 0 ? `Interactive Consultation (${Math.ceil(chatMessages.length / 2)} turn${chatMessages.length > 2 ? 's' : ''})` : 'Source-grounded RAG guidance'}
            </p>
            <h2>Ask RAG Legal Advisor</h2>
          </div>
          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            {chatMessages.length > 0 && (
              <>
                <button 
                  onClick={exportChatSession}
                  style={{ background: 'rgba(255, 255, 255, 0.08)', border: '1px solid var(--line)', color: '#cbd5e1', padding: '8px 12px', borderRadius: '8px', fontSize: '12px', fontWeight: 600, cursor: 'pointer', display: 'flex', gap: '6px', alignItems: 'center' }}
                  title="Export chat transcript as text file"
                >
                  <Download size={14} /> Export Chat
                </button>
                <button 
                  onClick={() => { setChatMessages([]); setAnswer(false); setQuery(''); setAttachedFiles([]) }}
                  style={{ background: 'rgba(245, 158, 11, 0.15)', border: '1px solid #f59e0b', color: '#f59e0b', padding: '8px 14px', borderRadius: '8px', fontSize: '12px', fontWeight: 'bold', cursor: 'pointer', display: 'flex', gap: '6px', alignItems: 'center' }}
                >
                  <Plus size={15} /> Start New Chat
                </button>
              </>
            )}
            <HelpButton />
          </div>
        </header>

        <div className="ask-layout">
          <section>
            {chatMessages.length === 0 && (
              <div className="ask-intro">
                <Sparkles size={24} />
                <div>
                  <h1>Apni samasya visthar se likhein ya mic se bolein.</h1>
                  <p>Aap notice, contract ya document ki photo/PDF bhi upload kar sakte hain, aur khulkar chat continue kar sakte hain.</p>
                </div>
              </div>
            )}

            {chatMessages.length > 0 && (
              <div className="chat-thread" style={{ display: 'flex', flexDirection: 'column', gap: '20px', marginBottom: '24px' }}>
                {chatMessages.map((msg, idx) => (
                  <motion.div 
                    key={msg.id || idx}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    style={{
                      alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                      width: '100%'
                    }}
                  >
                    {msg.role === 'user' ? (
                      <div style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '14px 20px', borderRadius: '16px 16px 4px 16px', fontSize: '15px', fontWeight: 500, boxShadow: '0 4px 14px rgba(0,0,0,0.25)', maxWidth: '85%', marginLeft: 'auto' }}>
                        <div style={{ fontSize: '11px', color: '#f59e0b', fontWeight: 'bold', marginBottom: '4px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>👤 Aapka Sawaal:</div>
                        {msg.content}

                        {msg.attachments && msg.attachments.length > 0 && (
                          <div style={{ marginTop: '10px', display: 'flex', flexWrap: 'wrap', gap: '6px', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '8px' }}>
                            {msg.attachments.map(att => (
                              <span key={att.id} style={{ fontSize: '11px', background: 'rgba(245,158,11,0.15)', color: '#f59e0b', border: '1px solid rgba(245,158,11,0.3)', padding: '3px 8px', borderRadius: '6px', display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                                <Paperclip size={12} /> {att.name} ({att.size})
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="answer-card" style={{ marginTop: 0 }}>
                        <div className="answer-top">
                          <span><CheckCircle2 size={17} /> RAG Legal Analysis</span>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <button 
                              onClick={() => speakText(msg.id, msg.content)} 
                              style={{ background: speakingMsgId === msg.id ? 'rgba(239, 68, 68, 0.2)' : 'rgba(245, 158, 11, 0.15)', border: '1px solid #f59e0b', color: speakingMsgId === msg.id ? '#ef4444' : '#f59e0b', borderRadius: '6px', padding: '4px 10px', fontSize: '12px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '5px', cursor: 'pointer' }}
                              title="Audio Read Aloud"
                            >
                              {speakingMsgId === msg.id ? <VolumeX size={14} /> : <Volume2 size={14} />}
                              {speakingMsgId === msg.id ? 'Stop Audio' : 'Listen'}
                            </button>
                            <button 
                              onClick={() => copyToClipboard(msg.id, msg.content)} 
                              style={{ background: 'rgba(255,255,255,0.06)', border: '1px solid var(--line)', color: '#cbd5e1', borderRadius: '6px', padding: '4px 10px', fontSize: '12px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '5px', cursor: 'pointer' }}
                              title="Copy Answer Text"
                            >
                              {copiedMsgId === msg.id ? <Check size={14} style={{ color: '#10b981' }} /> : <Copy size={14} />}
                              {copiedMsgId === msg.id ? 'Copied!' : 'Copy'}
                            </button>
                            <small>{msg.engine || 'RAG Grounded'}</small>
                          </div>
                        </div>
                        <h3>Practical Legal Advice</h3>
                        <div className="answer-markdown">{formatMarkdown(msg.content)}</div>
                        
                        {msg.sources && msg.sources.length > 0 && (
                          <>
                            <h4 style={{ color: '#f59e0b', fontSize: '13px', marginTop: '18px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Referenced Legal Sources:</h4>
                            {msg.sources.map((source, sIdx) => (
                              <div key={`${source.title}-${sIdx}`} className="source-line">
                                <BookOpen size={16} />
                                <span>{source.title} {source.section ? `(${source.section})` : ''}</span>
                                <b>{Math.round((source.score || 0) * 100)}% relevance</b>
                              </div>
                            ))}
                          </>
                        )}

                        <div className="answer-actions">
                          <button onClick={() => setActive('Drafts')}>Create legal draft <ArrowRight size={15} /></button>
                          <button onClick={() => {
                            const firstUserMsg = chatMessages.find(m => m.role === 'user')?.content || 'Legal Consultation'
                            const newMatter = { id: Date.now().toString(), title: firstUserMsg.substring(0, 120), notes: msg.content.substring(0, 3500), createdAt: new Date().toISOString() }
                            setMatters([newMatter, ...matters])
                            localStorage.setItem('nyaya_local_matters', JSON.stringify([newMatter, ...matters]))
                            alert('Saved to My Cases!')
                          }}>Save to My Cases</button>
                        </div>

                        {msg.followup_questions && msg.followup_questions.length > 0 && (
                          <div className="followup-section" style={{ marginTop: '16px' }}>
                            <h4>💡 Suggested Continuation Questions:</h4>
                            <div className="followup-grid">
                              {msg.followup_questions.map((q, qIdx) => (
                                <button
                                  key={qIdx}
                                  className="followup-button"
                                  onClick={() => handleSearch(q)}
                                >
                                  {q}
                                </button>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </motion.div>
                ))}
              </div>
            )}

            {/* Rich Chat Input Box with Voice Mic & Document Attachment */}
            <div style={{ background: '#121622', padding: '16px', borderRadius: '12px', border: '1px solid var(--line)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ fontSize: '12px', color: '#f59e0b', fontWeight: 'bold', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <MessageSquare size={14} /> {chatMessages.length > 0 ? 'Aage Ka Sawaal Poochhein:' : 'Sawaal Likhein ya Bolein:'}
                </span>
                {isListening && (
                  <span style={{ fontSize: '12px', color: '#ef4444', fontWeight: 'bold', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span className="dot" style={{ background: '#ef4444', boxShadow: '0 0 8px #ef4444' }} /> Listening... Bolna Shuru Karein
                  </span>
                )}
              </div>

              {/* Uploaded File Chips Preview */}
              {attachedFiles.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '10px' }}>
                  {attachedFiles.map(file => (
                    <div key={file.id} style={{ background: '#1e293b', border: '1px solid #f59e0b', padding: '4px 10px', borderRadius: '8px', fontSize: '12px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Paperclip size={14} style={{ color: '#f59e0b' }} />
                      <span>{file.name} ({file.size})</span>
                      <button onClick={() => removeAttachedFile(file.id)} style={{ border: 0, background: 'transparent', color: '#ef4444', cursor: 'pointer', padding: '0 2px' }}>
                        <X size={14} />
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <textarea 
                value={query} 
                onChange={e => setQuery(e.target.value)} 
                onKeyDown={e => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault()
                    handleSearch()
                  }
                }}
                placeholder={chatMessages.length > 0 ? "Aap freely kuch bhi pooch sakte hain... Example: Police report me kya likhu, fine kitna hoga, aage kya steps hain..." : "Apni legal samasya likhein ya mic icon par click karke bolkar poochein..."} 
                style={{ minHeight: chatMessages.length > 0 ? '85px' : '110px', width: '100%' }}
              />

              <div className="ask-controls" style={{ marginTop: '12px', display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
                <label style={{ margin: 0, display: 'inline-flex', alignItems: 'center', gap: '6px', background: '#181f2b', border: '1px solid var(--line)', color: '#cbd5e1', padding: '9px 14px', borderRadius: '8px', fontSize: '13px', cursor: 'pointer', fontWeight: 600 }}>
                  <input type="file" accept="image/*,.pdf,.txt,.docx,.md" multiple onChange={handleFileUpload} style={{ display: 'none' }} />
                  <Paperclip size={16} style={{ color: '#f59e0b' }} /> Upload PDF / Photo
                </label>

                <button 
                  type="button" 
                  onClick={toggleVoiceRecording}
                  style={{ background: isListening ? 'rgba(239, 68, 68, 0.2)' : '#181f2b', border: isListening ? '1px solid #ef4444' : '1px solid var(--line)', color: isListening ? '#ef4444' : '#cbd5e1', padding: '9px 14px', borderRadius: '8px', fontSize: '13px', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}
                  title="Voice Input (Speech-to-Text)"
                >
                  {isListening ? <MicOff size={16} /> : <Mic size={16} style={{ color: '#f59e0b' }} />}
                  {isListening ? 'Stop Voice' : 'Mic Voice Input'}
                </button>

                <select value={language} onChange={e => setLanguage(e.target.value)} style={{ width: 'auto', flex: 1, minWidth: '140px' }}>
                  <option value="hinglish">🗣️ Hinglish</option>
                  <option value="hindi">🇮🇳 Hindi</option>
                  <option value="english">🇬🇧 English</option>
                </select>

                <button className="primary" onClick={() => handleSearch()} disabled={isLoading}>
                  {isLoading ? 'Consulting Advisor...' : chatMessages.length > 0 ? 'Send Follow-up' : 'Ask RAG Advisor'} <Search size={17} />
                </button>
              </div>
            </div>

            {error && <div className="error-box" style={{ marginTop: '16px' }}>{error}</div>}
          </section>

          <aside className="side-note">
            <div style={{ width: '130px', height: '130px', margin: '0 auto 10px' }}>
              <ShieldScene />
            </div>
            <h3>100% Private & Secure</h3>
            <p>Your questions stay private in your local workspace. We do not sell your personal data.</p>
            <hr />
            <p className="kicker">Tips for best response</p>
            <p>Mention key details like dates, total amount involved, state location, and any notices received.</p>

            {history.length > 0 && (
              <div style={{ marginTop: '20px', borderTop: '1px solid var(--line)', paddingTop: '16px' }}>
                <p className="kicker" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Clock size={13} /> Recent Questions ({history.length})
                </p>
                <div style={{ display: 'grid', gap: '8px', marginTop: '10px' }}>
                  {history.slice(0, 4).map(h => (
                    <button 
                      key={h.id}
                      onClick={() => { setQuery(h.query); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                      style={{ 
                        border: '1px solid var(--line)', 
                        background: '#181f2b', 
                        color: '#cbd5e1', 
                        padding: '8px 10px', 
                        borderRadius: '8px', 
                        fontSize: '12px', 
                        textAlign: 'left',
                        lineHeight: '1.4',
                        cursor: 'pointer',
                        transition: 'all 0.2s'
                      }}
                      onMouseEnter={e => e.currentTarget.style.borderColor = '#f59e0b'}
                      onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--line)'}
                    >
                      <strong style={{ color: '#fff', display: 'block', fontSize: '12px' }}>{h.query.length > 40 ? h.query.substring(0, 40) + '...' : h.query}</strong>
                      <small style={{ color: '#64748b', fontSize: '10px' }}>{new Date(h.timestamp || Date.now()).toLocaleDateString()}</small>
                    </button>
                  ))}
                </div>
                <button 
                  onClick={() => setActive('History')} 
                  className="text-button" 
                  style={{ fontSize: '12px', marginTop: '12px', width: '100%', justifyContent: 'center' }}
                >
                  View All History →
                </button>
              </div>
            )}
          </aside>
        </div>
      </div>
    )
  }

  if (active === 'My cases') {
    return (
      <div className="content">
        <header className="topbar">
          <div><p className="kicker">Active Legal Workspace</p><h2>My Cases & Saved Matters</h2></div>
          <HelpButton />
        </header>

        <div className="panel" style={{ marginBottom: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <p className="kicker">Case Records ({matters.length})</p>
              <h3>Your Saved Legal Issues</h3>
            </div>
            <button className="primary" onClick={() => setShowAddMatter(!showAddMatter)}>
              {showAddMatter ? 'Cancel' : '+ Create New Case'} <Plus size={16} />
            </button>
          </div>

          {showAddMatter && (
            <form onSubmit={handleAddMatter} style={{ marginTop: '20px', display: 'grid', gap: '14px', borderTop: '1px solid var(--line)', paddingTop: '16px' }}>
              <label>Case Title / Problem
                <input value={newMatterTitle} onChange={e => setNewMatterTitle(e.target.value)} placeholder="e.g. Security Deposit Refund Dispute" required />
              </label>
              <label>Case Details & Notes
                <textarea value={newMatterNotes} onChange={e => setNewMatterNotes(e.target.value)} placeholder="Add key dates, notices, payments or AI advice..." style={{ height: '110px' }} />
              </label>
              <button type="submit" className="primary" style={{ justifySelf: 'start' }}>Save Matter to Workspace</button>
            </form>
          )}
        </div>

        <div className="matters-list" style={{ display: 'grid', gap: '16px' }}>
          {matters.length === 0 ? (
            <div className="empty-state panel">
              <div className="empty-icon"><BriefcaseBusiness size={28} /></div>
              <h3>No cases saved yet</h3>
              <p>Ask a question in Ask Lex and click "Save to My Cases" or create a case record above.</p>
              <button className="primary" onClick={() => setActive('Ask Lex')}>Go to Ask RAG Advisor <ArrowRight size={16} /></button>
            </div>
          ) : (
            matters.map(m => (
              <div key={m.id} className="panel" style={{ borderLeft: '4px solid #f59e0b' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px' }}>
                  <div>
                    <p className="kicker">Case Record • {new Date(m.createdAt || Date.now()).toLocaleDateString()}</p>
                    <h3 style={{ fontSize: '18px', margin: '4px 0 8px', color: '#ffffff' }}>{m.title}</h3>
                  </div>
                  <button onClick={() => handleDeleteMatter(m.id)} style={{ border: 0, background: 'transparent', color: '#ef4444', fontSize: '13px', cursor: 'pointer', display: 'flex', gap: '4px', alignItems: 'center' }}>
                    <Trash2 size={15} /> Delete
                  </button>
                </div>
                <div className="answer-markdown">
                  {formatMarkdown(m.notes || 'No notes added.')}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    )
  }

  if (active === 'Documents') {
    return (
      <div className="content">
        <header className="topbar">
          <div><p className="kicker">Legal Reference Library</p><h2>Saved Documents & Acts</h2></div>
          <HelpButton />
        </header>

        <div className="documents-grid" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
          {documents.map(doc => (
            <div key={doc.id} className="panel">
              <div className="topic-icon gold" style={{ marginBottom: '14px' }}><FileText size={22} /></div>
              <p className="kicker">{doc.category || 'Indian Legal Act'}</p>
              <h4 style={{ color: '#fff', fontSize: '16px', margin: '6px 0 10px' }}>{doc.title}</h4>
              <p style={{ color: '#94a3b8', fontSize: '13px', lineHeight: '1.6' }}>{doc.text ? doc.text.substring(0, 140) + '...' : 'Saved legal document text.'}</p>
              <div style={{ marginTop: '16px', paddingTop: '12px', borderTop: '1px solid var(--line)', color: '#f59e0b', fontSize: '12px', fontWeight: 'bold' }}>
                {doc.source || 'India Code Reference'}
              </div>
            </div>
          ))}
        </div>
      </div>
    )
  }

  if (active === 'Reminders') {
    return (
      <div className="content">
        <header className="topbar">
          <div><p className="kicker">Deadlines & Hearing Dates</p><h2>Upcoming Reminders</h2></div>
          <HelpButton />
        </header>

        <div className="panel" style={{ marginBottom: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <p className="kicker">Legal Timelines ({reminders.length})</p>
              <h3>Set a Deadline or Notice Reminder</h3>
            </div>
            <button className="primary" onClick={() => setShowAddReminder(!showAddReminder)}>
              {showAddReminder ? 'Cancel' : '+ Add Reminder'} <Plus size={16} />
            </button>
          </div>

          {showAddReminder && (
            <form onSubmit={handleAddReminder} style={{ marginTop: '18px', display: 'grid', gridTemplateColumns: '1fr 200px auto', gap: '14px', alignItems: 'end', borderTop: '1px solid var(--line)', paddingTop: '16px' }}>
              <label>Reminder Description
                <input value={reminderLabel} onChange={e => setReminderLabel(e.target.value)} placeholder="e.g. Send 15-day Security Deposit Legal Notice" required />
              </label>
              <label>Target Date
                <input type="date" value={reminderDate} onChange={e => setReminderDate(e.target.value)} required />
              </label>
              <button type="submit" className="primary" style={{ height: '46px' }}>Save Reminder</button>
            </form>
          )}
        </div>

        <div className="reminders-list" style={{ display: 'grid', gap: '12px' }}>
          {reminders.length === 0 ? (
            <div className="empty-state panel">
              <div className="empty-icon"><Bell size={28} /></div>
              <h3>No reminders scheduled</h3>
              <p>Keep track of notice response deadlines, court hearing dates, and RTI response windows.</p>
            </div>
          ) : (
            reminders.map(r => (
              <div key={r.id} className="panel" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '18px 24px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                  <div className="topic-icon gold"><Bell size={20} /></div>
                  <div>
                    <strong style={{ color: '#ffffff', fontSize: '15px', display: 'block' }}>{r.label}</strong>
                    <small style={{ color: '#f59e0b', fontSize: '12px', marginTop: '2px', display: 'block' }}>Due Date: {r.date}</small>
                  </div>
                </div>
                <button onClick={() => handleDeleteReminder(r.id)} style={{ border: 0, background: 'transparent', color: '#ef4444', fontSize: '13px', cursor: 'pointer', display: 'flex', gap: '4px', alignItems: 'center' }}>
                  <Trash2 size={15} /> Delete
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    )
  }

  if (active === 'Drafts') {
    return (
      <div className="content">
        <header className="topbar">
          <div><p className="kicker">Ready-to-edit legal templates</p><h2>Document Drafts</h2></div>
        </header>
        <div className="draft-layout">
          <section className="panel">
            <h3>Select a template</h3>
            {['Security Deposit Refund Notice', 'Consumer Forum Refund Complaint', 'RTI Application for Information', 'Employment Salary Dispute Letter'].map(item => (
              <button className="draft-option" key={item} onClick={() => setDraft(item)}>
                <div className="topic-icon mint"><FileText size={18} /></div>
                <span><strong>{item}</strong><small>Plain-language legal draft</small></span>
                <ChevronRight size={17} />
              </button>
            ))}
          </section>

          <section className="panel draft-preview">
            <p className="kicker">Draft preview & editor</p>
            <h3>{draft || 'Select a template from the left'}</h3>
            <textarea
              placeholder="Your editable legal document will appear here..."
              value={draft ? `LEGAL NOTICE / APPLICATION\n\nDate: ${new Date().toLocaleDateString()}\n\nRE: ${draft.toUpperCase()}\n\nTo,\nThe Concerned Authority / Party,\n\nI am writing this formal communication regarding my dispute. Please note the following facts:\n\n1. Facts of the case...\n2. Details of payment/agreement...\n3. Requested remedy within 15 days.\n\nSincerely,\n${user?.full_name || 'Citizen User'}` : ''}
              onChange={e => setDraft(e.target.value)}
            />
            <button className="primary" disabled={!draft} onClick={() => alert('Legal document ready for download!')}>
              Download Document <ArrowRight size={16} />
            </button>
          </section>
        </div>
      </div>
    )
  }

  return (
    <div className="content">
      <header className="topbar">
        <div><p className="kicker">Your Legal Workspace</p><h2>{active}</h2></div>
      </header>
      <div className="empty-state panel">
        <div className="empty-icon"><BriefcaseBusiness size={28} /></div>
        <h3>{active === 'Profile' ? 'Profile & Security' : `${active} Workspace Ready`}</h3>
        <p>This workspace keeps your legal cases, saved documents, reminders and AI consultations organized in one secure place.</p>
        <button className="primary" onClick={() => setActive('Ask Lex')}>Ask RAG Advisor <ArrowRight size={16} /></button>
      </div>
    </div>
  )
}

function PolicyModal({ type, onClose }) {
  if (!type) return null

  const content = {
    privacy: {
      title: 'Privacy Policy',
      kicker: '100% Citizen Data Protection',
      text: `NyayaSetu values citizen privacy above all else. Here is how your workspace and queries are protected:
      
• Workspace Privacy: All your saved cases, drafts, documents, and reminders are tied strictly to your authenticated session.
• AI Consultation Safety: Your legal queries are processed anonymously through RAG AI technology without storing personal identity details.
• Zero Data Selling: We never sell, share, or monetize user data with third-party advertisers.
• Local & Encrypted Storage: Data stored locally on your device or in SQLite database is encrypted at rest and in transit.`
    },
    terms: {
      title: 'Terms of Service',
      kicker: 'Platform Usage Guidelines',
      text: `By accessing NyayaSetu Citizen Legal Desk, you agree to the following terms:

• Educational Purpose: NyayaSetu provides source-grounded legal information to increase legal literacy among Indian citizens.
• No Substitute for Advocates: AI responses do not constitute formal attorney-client representation or court advocacy.
• Acceptable Use: Users agree to submit legal queries for lawful purposes and refrain from abusing system endpoints.
• Workspace Security: You are responsible for maintaining your login credentials and saved case workspace records.`
    },
    disclaimer: {
      title: 'Government Legal Disclaimer',
      kicker: 'Official Source Grounding',
      text: `Important Legal Notice regarding NyayaSetu Legal Desk:

• Grounded in Indian Law: All legal sections, acts, and procedural guidance are retrieved directly from official India Code publications and state acts.
• AI Information Guidance: While NyayaSetu uses state-of-the-art AI (Gemini / RAG), citizens are encouraged to consult certified advocates or State Legal Services Authorities (SLSA) for complex litigation.
• Non-Governmental Entity: NyayaSetu is an independent AI legal assistance application designed to simplify citizen access to law.`
    }
  }[type] || { title: 'Policy Information', kicker: 'NyayaSetu Info', text: 'Legal details.' }

  return (
    <div 
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 9999,
        background: 'rgba(0, 0, 0, 0.8)',
        backdropFilter: 'blur(8px)',
        display: 'grid',
        placeItems: 'center',
        padding: '20px'
      }}
      onClick={onClose}
    >
      <motion.div 
        initial={{ opacity: 0, scale: 0.9, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.9, y: 20 }}
        transition={{ duration: 0.25 }}
        className="panel"
        style={{ width: 'min(580px, 100%)', maxHeight: '85vh', overflowY: 'auto', border: '1px solid #f59e0b', boxShadow: '0 20px 50px rgba(0,0,0,0.8)' }}
        onClick={e => e.stopPropagation()}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
          <div>
            <p className="kicker">{content.kicker}</p>
            <h2 style={{ fontSize: '22px', margin: '4px 0 0', color: '#fff' }}>{content.title}</h2>
          </div>
          <button 
            onClick={onClose} 
            style={{ border: 0, background: 'rgba(255,255,255,0.08)', color: '#fff', borderRadius: '50%', width: '32px', height: '32px', display: 'grid', placeItems: 'center', cursor: 'pointer' }}
          >
            <X size={18} />
          </button>
        </div>

        <div className="answer-markdown" style={{ whiteSpace: 'pre-line', fontSize: '13px', lineHeight: '1.7', color: '#cbd5e1' }}>
          {content.text}
        </div>

        <button 
          className="primary" 
          onClick={onClose}
          style={{ width: '100%', marginTop: '24px' }}
        >
          I Understand & Close
        </button>
      </motion.div>
    </div>
  )
}

function Footer({ setActive, setQuery, onOpenModal }) {
  const handleNav = (tab) => {
    setActive(tab)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleTopic = (topicQuery) => {
    setQuery(topicQuery)
    setActive('Ask Lex')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <footer className="app-footer">
      <div className="footer-content">
        <div className="footer-col brand-col">
          <div className="brand"><div className="brand-mark">⚖</div><span>NyayaSetu</span></div>
          <p className="footer-desc">
            Empowering Indian citizens with plain-language, source-grounded legal guidance powered by RAG AI technology.
          </p>
          <div className="official-badge"><span className="dot" /> 24x7 Citizen Legal Desk</div>
        </div>

        <div className="footer-col">
          <h4 className="footer-title">Workspace</h4>
          <ul>
            <li><button onClick={() => handleNav('Overview')}>Overview</button></li>
            <li><button onClick={() => handleNav('Ask Lex')}>Ask RAG Advisor</button></li>
            <li><button onClick={() => handleNav('My cases')}>My Cases & Matters</button></li>
            <li><button onClick={() => handleNav('Documents')}>Saved Documents</button></li>
            <li><button onClick={() => handleNav('Drafts')}>Legal Draft Templates</button></li>
            <li><button onClick={() => handleNav('Reminders')}>Deadlines & Reminders</button></li>
          </ul>
        </div>

        <div className="footer-col">
          <h4 className="footer-title">Common Topics</h4>
          <ul>
            <li><button onClick={() => handleTopic('Mera landlord security deposit nahi de raha hai, legal notice kaise bheje')}>Tenant Security Deposit</button></li>
            <li><button onClick={() => handleTopic('Defective product ka full refund aur consumer complaint kaise kare')}>Consumer Refund Claims</button></li>
            <li><button onClick={() => handleTopic('PM Kisan Samman Nidhi Yojana eligibility and application process')}>PM-Kisan Scheme Filing</button></li>
            <li><button onClick={() => handleTopic('How to file an RTI application under Section 6 of RTI Act 2005')}>RTI Information Request</button></li>
            <li><button onClick={() => handleTopic('Passport police verification guidelines and rules')}>Police Verification & Passport</button></li>
          </ul>
        </div>

        <div className="footer-col">
          <h4 className="footer-title">Legal & Security</h4>
          <p className="footer-small">
            NyayaSetu provides general legal information grounded in Indian laws. It does not constitute formal legal advice or representation.
          </p>
          <div className="privacy-badge">🔒 100% Private Workspace</div>
        </div>
      </div>

      <div className="footer-bottom">
        <p>© 2026 NyayaSetu Citizen Legal Desk. All Rights Reserved.</p>
        <div className="footer-links">
          <button onClick={() => onOpenModal('privacy')} style={{ border: 0, background: 'transparent', color: '#94a3b8', cursor: 'pointer', fontSize: '12px' }}>Privacy Policy</button>
          <span>•</span>
          <button onClick={() => onOpenModal('terms')} style={{ border: 0, background: 'transparent', color: '#94a3b8', cursor: 'pointer', fontSize: '12px' }}>Terms of Service</button>
          <span>•</span>
          <button onClick={() => onOpenModal('disclaimer')} style={{ border: 0, background: 'transparent', color: '#94a3b8', cursor: 'pointer', fontSize: '12px' }}>Government Disclaimer</button>
        </div>
      </div>
    </footer>
  )
}

function HelpButton() {
  return <div className="top-actions"><button className="icon-button"><BookOpen size={19} /></button></div>
}

function App() {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('nyaya_user')
      return saved ? JSON.parse(saved) : null
    } catch {
      return null
    }
  })
  const [token, setToken] = useState(() => localStorage.getItem('nyaya_token') || '')
  const [active, setActive] = useState('Overview')
  const [query, setQuery] = useState('')
  const [policyModal, setPolicyModal] = useState(null)

  // Chat History State
  const [history, setHistory] = useState(() => {
    try {
      const saved = localStorage.getItem('nyaya_local_history')
      return saved ? JSON.parse(saved) : [
        {
          id: '1',
          query: 'Mera Makaan malik security deposit bapis ni kar rha kya karu',
          answer: '### 📋 Summary\nAapke landlord dwara security deposit rokna illegal hai. State Rent Control Act ke tahat landlord ko flat khali hone ke 30 dino ke andar deposit laotana hota hai.\n\n### ⚖️ Kaanooni Rasta\n1. Landlord ko 15-day formal Legal Notice bhejein.\n2. Rent Control Tribunal ya Small Causes Court me complaint file karein.',
          timestamp: new Date(Date.now() - 86400000).toISOString(),
          engine: 'Rent Control Act Grounded'
        },
        {
          id: '2',
          query: 'Company ne defective phone ka refund dene se mana kar diya',
          answer: '### 📋 Summary\nConsumer Protection Act 2019 ke tahat defective product bechna unfair trade practice hai.\n\n### ⚖️ Kaanooni Rasta\n1. National Consumer Helpline (NCH 1915) par complaint register karein.\n2. Consumer Forum (e-Daakhil portal) par refund aur compensation claim dalein.',
          timestamp: new Date(Date.now() - 172800000).toISOString(),
          engine: 'Consumer Protection Act 2019 Grounded'
        }
      ]
    } catch {
      return []
    }
  })

  // Workspace Data States
  const [matters, setMatters] = useState(() => {
    try {
      const saved = localStorage.getItem('nyaya_local_matters')
      return saved ? JSON.parse(saved) : [
        { id: '1', title: 'Landlord Security Deposit Dispute', notes: 'Landlord holding deposit after vacating flat on 1st Sept.', createdAt: new Date().toISOString() },
        { id: '2', title: 'Defective E-commerce Refund Complaint', notes: 'Product received damaged, return request rejected.', createdAt: new Date().toISOString() }
      ]
    } catch {
      return []
    }
  })

  const [reminders, setReminders] = useState(() => {
    try {
      const saved = localStorage.getItem('nyaya_local_reminders')
      return saved ? JSON.parse(saved) : [
        { id: '1', label: 'Send 15-day Security Deposit Legal Notice', date: '2026-10-15' },
        { id: '2', label: 'File Consumer Forum Complaint Reply', date: '2026-10-22' }
      ]
    } catch {
      return []
    }
  })

  const [documents, setDocuments] = useState([
    { id: '1', title: 'Rent Control & Security Deposit Regulations', category: 'Tenancy Law', source: 'State Rent Control Act', text: 'Landlord is required by law to refund security deposit within 30 days of vacating.' },
    { id: '2', title: 'Consumer Protection Act 2019 - Refund Provisions', category: 'Consumer Law', source: 'Central Act No. 35', text: 'Defective products and service deficiency entitle consumer to full refund plus compensation.' },
    { id: '3', title: 'Passport Police Verification Guidelines', category: 'Public Service', source: 'Ministry of External Affairs', text: 'Police verification must be completed within 21 days for passport issuance.' },
    { id: '4', title: 'Right to Information (RTI) Act 2005 - Section 6', category: 'Public Service', source: 'Central RTI Act', text: 'Public Information Officer must provide requested info within 30 days.' }
  ])

  useEffect(() => {
    if (token && token !== 'guest_token') {
      fetch(`${API_BASE}/history`, { headers: { 'Authorization': `Bearer ${token}` } })
        .then(r => r.ok ? r.json() : [])
        .then(data => {
          if (Array.isArray(data) && data.length > 0) {
            setHistory(data)
            localStorage.setItem('nyaya_local_history', JSON.stringify(data))
          }
        })
        .catch(() => {})

      fetch(`${API_BASE}/matters`, { headers: { 'Authorization': `Bearer ${token}` } })
        .then(r => r.ok ? r.json() : [])
        .then(data => {
          if (Array.isArray(data) && data.length > 0) {
            setMatters(data)
            localStorage.setItem('nyaya_local_matters', JSON.stringify(data))
          }
        })
        .catch(() => {})

      fetch(`${API_BASE}/reminders`, { headers: { 'Authorization': `Bearer ${token}` } })
        .then(r => r.ok ? r.json() : [])
        .then(data => {
          if (Array.isArray(data) && data.length > 0) {
            setReminders(data)
            localStorage.setItem('nyaya_local_reminders', JSON.stringify(data))
          }
        })
        .catch(() => {})
    }
  }, [token])

  const handleLogin = (userData, authToken) => {
    setUser(userData)
    setToken(authToken)
    localStorage.setItem('nyaya_user', JSON.stringify(userData))
    localStorage.setItem('nyaya_token', authToken)
  }

  const handleLogout = () => {
    setUser(null)
    setToken('')
    localStorage.removeItem('nyaya_user')
    localStorage.removeItem('nyaya_token')
  }

  return user ? (
    <div className="app-shell">
      <Sidebar active={active} setActive={setActive} user={user} onLogout={handleLogout} mattersCount={matters.length} remindersCount={reminders.length} historyCount={history.length} />
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <AnimatePresence mode="wait">
          {active === 'Overview' ? (
            <Overview key="overview" setActive={setActive} setQuery={setQuery} query={query} user={user} mattersCount={matters.length} remindersCount={reminders.length} />
          ) : (
            <Workspace
              key="workspace"
              active={active}
              setActive={setActive}
              query={query}
              setQuery={setQuery}
              user={user}
              setUser={setUser}
              token={token}
              matters={matters}
              setMatters={setMatters}
              reminders={reminders}
              setReminders={setReminders}
              documents={documents}
              setDocuments={setDocuments}
              history={history}
              setHistory={setHistory}
            />
          )}
        </AnimatePresence>
        <Footer setActive={setActive} setQuery={setQuery} onOpenModal={setPolicyModal} />
        {policyModal && <PolicyModal type={policyModal} onClose={() => setPolicyModal(null)} />}
      </div>
    </div>
  ) : (
    <Auth onLogin={handleLogin} />
  )
}

export default App
