import React, { useEffect, useRef, useState } from 'react'
import { getCurriculumLevel, CurriculumItem, AssessResult, getLLMFeedback, askFollowup, transcribeAudio } from '../../api/client'
import { useAuthContext } from '../../context/AuthContext'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'
import ScoreCard from '../../components/ScoreCard'

// ── Follow-up chat with Tara (reused from Level 5) ────────────────────────────
interface ChatMessage { role: 'tara' | 'user'; text: string }

function TaraChat({ initialFeedback }: { initialFeedback: string }) {
  const [messages, setMessages] = useState<ChatMessage[]>([{ role: 'tara', text: initialFeedback }])
  const [input, setInput]       = useState('')
  const [sending, setSending]   = useState(false)
  const bottomRef               = useRef<HTMLDivElement>(null)

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const handleSend = async () => {
    const q = input.trim()
    if (!q || sending) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: q }])
    setSending(true)
    const answer = await askFollowup(initialFeedback, q)
    setSending(false)
    setMessages(prev => [...prev, { role: 'tara', text: answer ?? 'Sorry, I could not answer right now. Try again!' }])
  }

  return (
    <div style={{ background: 'rgba(86,204,242,0.08)', border: '1px solid rgba(86,204,242,0.3)', borderRadius: 14, marginTop: 14, overflow: 'hidden' }}>
      <div style={{ padding: '10px 16px', borderBottom: '1px solid rgba(86,204,242,0.15)', display: 'flex', alignItems: 'center', gap: 8 }}>
        <span>🤖</span>
        <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#56CCF2', textTransform: 'uppercase', letterSpacing: 1 }}>Tara's AI Feedback</span>
        <span style={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.35)', marginLeft: 'auto' }}>Ask follow-up questions</span>
      </div>
      <div style={{ padding: '12px 14px', maxHeight: 260, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10 }}>
        {messages.map((msg, i) => (
          <div key={i} style={{ display: 'flex', justifyContent: msg.role === 'tara' ? 'flex-start' : 'flex-end' }}>
            <div style={{
              maxWidth: '88%', borderRadius: 12, padding: '9px 13px', fontSize: '0.88rem', lineHeight: 1.6,
              background: msg.role === 'tara' ? 'rgba(86,204,242,0.12)' : 'rgba(102,126,234,0.25)',
              border: msg.role === 'tara' ? '1px solid rgba(86,204,242,0.2)' : '1px solid rgba(102,126,234,0.3)',
              color: 'rgba(255,255,255,0.92)',
            }}>
              {msg.role === 'tara' && <div style={{ fontSize: '0.68rem', color: '#56CCF2', fontWeight: 700, marginBottom: 4 }}>🤖 Tara</div>}
              {msg.text}
            </div>
          </div>
        ))}
        {sending && (
          <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
            <div style={{ background: 'rgba(86,204,242,0.1)', borderRadius: 12, padding: '9px 13px', fontSize: '0.85rem', color: 'rgba(255,255,255,0.5)' }}>
              🤖 Tara is thinking…
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
      <div style={{ padding: '10px 12px', borderTop: '1px solid rgba(86,204,242,0.15)', display: 'flex', gap: 8 }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() } }}
          placeholder="Ask Tara anything about your answer…"
          disabled={sending}
          style={{ flex: 1, background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: 10, padding: '9px 12px', color: 'white', fontSize: '0.88rem', outline: 'none' }}
        />
        <button
          onClick={handleSend}
          disabled={!input.trim() || sending}
          style={{
            padding: '9px 16px', borderRadius: 10, border: 'none', fontWeight: 700, fontSize: '0.88rem',
            background: input.trim() && !sending ? 'linear-gradient(135deg,#56CCF2,#2F80ED)' : 'rgba(255,255,255,0.1)',
            color: input.trim() && !sending ? 'white' : 'rgba(255,255,255,0.3)',
            cursor: input.trim() && !sending ? 'pointer' : 'not-allowed',
          }}
        >Send</button>
      </div>
    </div>
  )
}

// ── AI Feedback button → chat ─────────────────────────────────────────────────
function ContentScoreBadge({ score }: { score: number }) {
  const color = score >= 80 ? '#4CAF50' : score >= 50 ? '#FF9800' : '#F44336'
  const label = score >= 80 ? 'Great answer!' : score >= 50 ? 'Partial answer' : 'Needs improvement'
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, background: `${color}18`, border: `1px solid ${color}44`, borderRadius: 12, padding: '10px 14px', marginBottom: 12 }}>
      <div style={{ textAlign: 'center', minWidth: 52 }}>
        <div style={{ fontSize: '1.5rem', fontWeight: 900, color, lineHeight: 1 }}>{score}%</div>
        <div style={{ fontSize: '0.65rem', color: 'rgba(255,255,255,0.5)', marginTop: 2 }}>Content</div>
      </div>
      <div style={{ flex: 1 }}>
        <div style={{ fontWeight: 700, fontSize: '0.88rem', color }}>{label}</div>
        <div style={{ height: 4, background: 'rgba(255,255,255,0.1)', borderRadius: 4, marginTop: 4 }}>
          <div style={{ height: '100%', borderRadius: 4, width: `${score}%`, background: color, transition: 'width 0.6s ease' }} />
        </div>
      </div>
    </div>
  )
}

function AIFeedbackSection({ prompt, transcribed, scoreResult }: { prompt: string; transcribed: string; scoreResult: AssessResult }) {
  const [feedback, setFeedback]       = useState<string | null>(null)
  const [contentScore, setContentScore] = useState<number>(0)
  const [loading, setLoading]         = useState(false)
  const [asked, setAsked]             = useState(false)

  const handleAsk = () => {
    setAsked(true)
    setLoading(true)
    getLLMFeedback(prompt, transcribed, 7, scoreResult).then(res => {
      setFeedback(res?.feedback ?? null)
      setContentScore(res?.content_score ?? 0)
      setLoading(false)
    })
  }

  if (!asked) return (
    <button
      onClick={handleAsk}
      style={{
        width: '100%', padding: '12px 0', marginTop: 12, borderRadius: 12,
        border: '1.5px solid rgba(86,204,242,0.5)', background: 'rgba(86,204,242,0.1)',
        color: '#56CCF2', fontWeight: 700, fontSize: '0.95rem', cursor: 'pointer',
      }}
    >
      🤖 Ask Tara for AI Feedback on my answer
    </button>
  )

  if (loading) return (
    <div style={{ marginTop: 12, background: 'rgba(86,204,242,0.1)', borderRadius: 12, padding: '12px 16px', color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem' }}>
      🤖 Tara is evaluating your answer…
    </div>
  )

  if (!feedback) return null
  return (
    <div style={{ marginTop: 12 }}>
      {contentScore > 0 && <ContentScoreBadge score={contentScore} />}
      <TaraChat initialFeedback={feedback} />
    </div>
  )
}

// ── Prompt card ───────────────────────────────────────────────────────────────
function PromptCard({ item, index }: { item: CurriculumItem; index: number }) {
  const [expanded, setExpanded] = useState(false)
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)
  const [actualAnswer, setActualAnswer] = useState<string>('')   // Whisper transcription of child's real answer
  const [micKey, setMicKey] = useState(0)

  const handleRetry = () => { setScoreResult(null); setActualAnswer(''); setMicKey(k => k + 1) }

  // Called by MicButton with both the score result AND the raw audio blob
  const handleScore = (result: AssessResult, audioBlob?: Blob) => {
    setScoreResult(result)
    // Transcribe the child's actual answer using Whisper (independent of pronunciation scoring)
    if (audioBlob) {
      transcribeAudio(audioBlob).then(text => {
        setActualAnswer(text || result.transcribed || 'The child spoke an answer.')
      })
    } else {
      setActualAnswer(result.transcribed || 'The child spoke an answer.')
    }
  }

  return (
    <div style={{
      background: 'rgba(0,0,0,0.25)', borderRadius: 16, marginBottom: 12,
      border: expanded ? '1.5px solid rgba(102,126,234,0.5)' : '1.5px solid transparent',
      transition: 'border-color 0.2s', overflow: 'hidden',
    }}>
      <button
        onClick={() => { setExpanded(e => !e); setScoreResult(null); setMicKey(k => k + 1) }}
        style={{ width: '100%', padding: '16px 18px', background: 'transparent', border: 'none', color: 'white', cursor: 'pointer', display: 'flex', alignItems: 'flex-start', gap: 12, textAlign: 'left' }}
      >
        <div style={{ background: 'linear-gradient(135deg,#667eea,#764ba2)', borderRadius: 10, width: 32, height: 32, display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 900, fontSize: '0.85rem', flexShrink: 0, marginTop: 2 }}>
          {index + 1}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: '1rem', lineHeight: 1.4, marginBottom: 4 }}>{item.text}</div>
          {item.hindi_hint && <div style={{ color: 'rgba(255,255,255,0.55)', fontSize: '0.85rem' }}>{item.hindi_hint}</div>}
        </div>
        <span style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.85rem', flexShrink: 0 }}>{expanded ? '▲' : '▼'}</span>
      </button>

      {expanded && (
        <div style={{ padding: '0 18px 18px' }}>
          <div style={{ background: 'rgba(102,126,234,0.15)', borderRadius: 10, padding: '12px 14px', marginBottom: 14, fontSize: '0.9rem', lineHeight: 1.5 }}>
            ✏️ <strong>Think of your answer, then speak it clearly!</strong><br />
            <span style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.85rem' }}>
              Tara scores your pronunciation + gives AI feedback on what you said.
            </span>
          </div>

          <HearButton text={item.text} mode="slow" label="🔊 Hear the question" style={{ marginBottom: 10 }} />

          {!scoreResult ? (
            <MicButton key={micKey} targetText={item.text} level={7} onScore={handleScore} />
          ) : (
            <div>
              <ScoreCard result={scoreResult} onRetry={handleRetry} />
              <AIFeedbackSection
                prompt={item.text}
                transcribed={actualAnswer || scoreResult.transcribed || 'The child spoke an answer.'}
                scoreResult={scoreResult}
              />
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ── Main ──────────────────────────────────────────────────────────────────────
export default function Level7Paragraphs() {
  const { token } = useAuthContext()
  const [items, setItems] = useState<CurriculumItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getCurriculumLevel(7, token ?? '').then(data => { setItems(data); setLoading(false) })
  }, [token])

  if (loading) return <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>✏️ Loading prompts...</div>

  return (
    <div>
      <div style={{ background: 'rgba(255,152,0,0.12)', border: '1px solid rgba(255,152,0,0.3)', borderRadius: 12, padding: '12px 16px', marginBottom: 18, fontSize: '0.9rem', lineHeight: 1.5 }}>
        ✏️ <strong>Speak & Write</strong> — Hear the question, speak your answer. Get pronunciation score + AI feedback from Tara.
      </div>
      {items.map((item, i) => <PromptCard key={item.id} item={item} index={i} />)}
      {items.length === 0 && <div style={{ textAlign: 'center', color: 'rgba(255,255,255,0.5)', padding: 20 }}>No prompts found.</div>}
    </div>
  )
}
