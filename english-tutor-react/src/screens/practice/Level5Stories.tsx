import React, { useEffect, useRef, useState } from 'react'
import { getStories, Story, AssessResult, getPhonemeFeedback, askFollowup } from '../../api/client'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'
import ScoreCard from '../../components/ScoreCard'

// ── Tara's LLM feedback box — button triggered ───────────────────────────────
function TaraFeedbackBox({ targetText, result }: { targetText: string; result: AssessResult }) {
  const [feedback, setFeedback] = useState<string | null>(null)
  const [loading, setLoading]   = useState(false)
  const [asked, setAsked]       = useState(false)

  const handleAsk = () => {
    setAsked(true)
    setLoading(true)
    getPhonemeFeedback(targetText, result, 5).then(res => {
      setFeedback(res?.feedback ?? null)
      setLoading(false)
    })
  }

  if (!asked) return (
    <button
      onClick={handleAsk}
      style={{
        width: '100%', padding: '13px 0', marginBottom: 14, borderRadius: 12,
        border: '1.5px solid rgba(86,204,242,0.5)',
        background: 'rgba(86,204,242,0.1)', color: '#56CCF2',
        fontWeight: 700, fontSize: '0.95rem', cursor: 'pointer',
        transition: 'all 0.2s',
      }}
      onMouseEnter={e => (e.currentTarget.style.background = 'rgba(86,204,242,0.2)')}
      onMouseLeave={e => (e.currentTarget.style.background = 'rgba(86,204,242,0.1)')}
    >
      🤖 Ask Tara for AI Feedback
    </button>
  )

  if (loading) return (
    <div style={{ background: 'rgba(86,204,242,0.1)', border: '1px solid rgba(86,204,242,0.2)', borderRadius: 12, padding: '14px 16px', marginBottom: 14, color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem' }}>
      🤖 Tara is reading your results…
    </div>
  )

  if (!feedback) return null

  return <TaraChat initialFeedback={feedback} />
}

// ── Follow-up chat thread ────────────────────────────────────────────────────
interface ChatMessage { role: 'tara' | 'user'; text: string }

function TaraChat({ initialFeedback }: { initialFeedback: string }) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: 'tara', text: initialFeedback },
  ])
  const [input, setInput]       = useState('')
  const [sending, setSending]   = useState(false)
  const bottomRef               = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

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

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  return (
    <div style={{ background: 'rgba(86,204,242,0.08)', border: '1px solid rgba(86,204,242,0.3)', borderRadius: 14, marginBottom: 14, overflow: 'hidden' }}>
      {/* Header */}
      <div style={{ padding: '10px 16px', borderBottom: '1px solid rgba(86,204,242,0.15)', display: 'flex', alignItems: 'center', gap: 8 }}>
        <span style={{ fontSize: '1.1rem' }}>🤖</span>
        <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#56CCF2', textTransform: 'uppercase', letterSpacing: 1 }}>Tara's AI Feedback</span>
        <span style={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.35)', marginLeft: 'auto' }}>Ask follow-up questions below</span>
      </div>

      {/* Chat messages */}
      <div style={{ padding: '12px 14px', maxHeight: 320, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10 }}>
        {messages.map((msg, i) => (
          <div key={i} style={{ display: 'flex', justifyContent: msg.role === 'tara' ? 'flex-start' : 'flex-end' }}>
            <div style={{
              maxWidth: '88%', borderRadius: 12, padding: '9px 13px', fontSize: '0.9rem', lineHeight: 1.6,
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

      {/* Input */}
      <div style={{ padding: '10px 12px', borderTop: '1px solid rgba(86,204,242,0.15)', display: 'flex', gap: 8 }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Ask Tara anything… e.g. 'How do I say the r sound?'"
          disabled={sending}
          style={{
            flex: 1, background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.15)',
            borderRadius: 10, padding: '9px 12px', color: 'white', fontSize: '0.88rem',
            outline: 'none',
          }}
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
        >
          Send
        </button>
      </div>
    </div>
  )
}

// ── Difficulty badge ──────────────────────────────────────────────────────────
const DIFF: Record<number, { label: string; color: string }> = {
  1: { label: 'Easy',   color: '#4CAF50' },
  2: { label: 'Medium', color: '#FF9800' },
  3: { label: 'Hard',   color: '#F44336' },
}

// ── Story card grid ───────────────────────────────────────────────────────────
function StoryGrid({ stories, onSelect }: { stories: Story[]; onSelect: (s: Story) => void }) {
  return (
    <div>
      <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem', marginBottom: 14 }}>
        Choose a story — read it aloud and Tara will analyse your pronunciation, fluency, and speed.
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(155px, 1fr))', gap: 12 }}>
        {stories.map(story => {
          const diff = DIFF[story.difficulty] ?? DIFF[2]
          return (
            <button
              key={story.id}
              onClick={() => onSelect(story)}
              style={{
                background: 'rgba(0,0,0,0.3)', border: '1.5px solid rgba(255,255,255,0.12)',
                borderRadius: 16, padding: '16px 12px', cursor: 'pointer', color: 'white',
                textAlign: 'center', transition: 'all 0.2s',
              }}
              onMouseEnter={e => (e.currentTarget.style.borderColor = 'rgba(102,126,234,0.7)')}
              onMouseLeave={e => (e.currentTarget.style.borderColor = 'rgba(255,255,255,0.12)')}
            >
              <div style={{ fontSize: '2.2rem', marginBottom: 8 }}>{story.image}</div>
              <div style={{ fontWeight: 700, fontSize: '0.95rem', lineHeight: 1.3, marginBottom: 6 }}>{story.title}</div>
              <div style={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.4)', marginBottom: 6 }}>
                {story.sentence_count} sentences · {story.theme}
              </div>
              <span style={{
                fontSize: '0.7rem', borderRadius: 6, padding: '2px 8px',
                background: `${diff.color}33`, color: diff.color,
              }}>
                {diff.label}
              </span>
            </button>
          )
        })}
      </div>
      {stories.length === 0 && (
        <div style={{ textAlign: 'center', color: 'rgba(255,255,255,0.5)', padding: 20 }}>
          No stories found.
        </div>
      )}
    </div>
  )
}

// ── Story-specific analysis panel (shown above ScoreCard) ─────────────────────
function StoryAnalysis({ result }: { result: AssessResult }) {
  const metrics = [
    {
      label: 'Pronunciation',
      value: Math.round(result.accuracy_score ?? result.phoneme_score),
      icon: '🗣️',
      hint: 'How correctly you said each sound',
    },
    {
      label: 'Fluency',
      value: Math.round(result.fluency_score ?? 0),
      icon: '🌊',
      hint: 'How smoothly you read — no long pauses',
    },
    {
      label: 'Completeness',
      value: Math.round(result.completeness ?? 0),
      icon: '✅',
      hint: 'How many words you read from the story',
    },
  ]

  const getColor = (v: number) => v >= 80 ? '#4CAF50' : v >= 60 ? '#FF9800' : '#F44336'

  return (
    <div style={{ background: 'rgba(0,0,0,0.3)', borderRadius: 16, padding: '16px', marginBottom: 16 }}>
      <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 12 }}>
        📊 Story Reading Analysis
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
        {metrics.map(m => (
          <div key={m.label} style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '1.5rem', marginBottom: 4 }}>{m.icon}</div>
            <div style={{ fontSize: '1.6rem', fontWeight: 900, color: getColor(m.value), lineHeight: 1 }}>
              {m.value}%
            </div>
            <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(255,255,255,0.7)', marginTop: 4 }}>
              {m.label}
            </div>
            {/* Bar */}
            <div style={{ height: 4, background: 'rgba(255,255,255,0.1)', borderRadius: 4, marginTop: 6 }}>
              <div style={{ height: '100%', borderRadius: 4, width: `${m.value}%`, background: getColor(m.value), transition: 'width 0.6s ease' }} />
            </div>
          </div>
        ))}
      </div>

      {/* Fluency tip */}
      {(result.fluency_score ?? 0) < 70 && (
        <div style={{ marginTop: 12, background: 'rgba(255,152,0,0.15)', borderRadius: 10, padding: '8px 12px', fontSize: '0.83rem', color: 'rgba(255,255,255,0.8)' }}>
          🌊 <strong>Fluency tip:</strong> Read at a steady pace — don't pause too long between words.
        </div>
      )}
      {(result.completeness ?? 0) < 80 && (
        <div style={{ marginTop: 8, background: 'rgba(244,67,54,0.15)', borderRadius: 10, padding: '8px 12px', fontSize: '0.83rem', color: 'rgba(255,255,255,0.8)' }}>
          📝 <strong>Completeness tip:</strong> Try to read all the words — don't skip any lines!
        </div>
      )}
      {(result.accuracy_score ?? result.phoneme_score) >= 80 &&
       (result.fluency_score ?? 0) >= 80 &&
       (result.completeness ?? 0) >= 90 && (
        <div style={{ marginTop: 12, background: 'rgba(76,175,80,0.2)', borderRadius: 10, padding: '10px 14px', fontSize: '0.88rem', fontWeight: 700, color: '#4CAF50', textAlign: 'center' }}>
          🎉 Excellent reading! You're a story star!
        </div>
      )}
    </div>
  )
}

// ── Full story reader ─────────────────────────────────────────────────────────
function StoryReader({ story, onBack }: { story: Story; onBack: () => void }) {
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)
  const [micKey, setMicKey] = useState(0)

  // Join all sentences into one full text
  const fullText = story.sentences.map(s => s.text).join(' ')

  const handleRetry = () => { setScoreResult(null); setMicKey(k => k + 1) }

  return (
    <div>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
        <button
          onClick={onBack}
          style={{ background: 'transparent', border: '1.5px solid rgba(255,255,255,0.3)', color: 'white', borderRadius: 10, padding: '6px 14px', cursor: 'pointer', fontSize: '0.9rem' }}
        >
          ← Stories
        </button>
        <div>
          <div style={{ fontWeight: 700, fontSize: '1.05rem' }}>{story.image} {story.title}</div>
          <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.45)' }}>
            {story.sentence_count} sentences · {story.theme} · {DIFF[story.difficulty]?.label ?? 'Medium'}
          </div>
        </div>
      </div>

      {!scoreResult ? (
        <>
          {/* Instructions */}
          <div style={{ background: 'rgba(102,126,234,0.15)', borderRadius: 12, padding: '12px 16px', marginBottom: 14, fontSize: '0.88rem', lineHeight: 1.5 }}>
            📖 <strong>Read the whole story aloud.</strong> Speak clearly at a steady pace. Pause at <strong>.</strong> and take a tiny breath at <strong>,</strong>
          </div>

          {/* Full story text */}
          <div style={{ background: 'rgba(0,0,0,0.3)', borderRadius: 16, padding: '20px', marginBottom: 14 }}>
            <div style={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.35)', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 12 }}>
              📖 Story
            </div>
            <div style={{ fontSize: '1.05rem', lineHeight: 2, color: 'white' }}>
              {story.sentences.map((sentence, i) => (
                <span key={i}>
                  {sentence.text}{' '}
                </span>
              ))}
            </div>
          </div>

          {/* Hear button */}
          <HearButton
            text={fullText}
            mode="slow"
            label="🔊 Hear the story first"
            style={{ marginBottom: 12 }}
          />

          {/* Record button */}
          <MicButton
            key={micKey}
            targetText={fullText}
            level={5}
            onScore={setScoreResult}
          />
        </>
      ) : (
        <>
          {/* Story analysis panel */}
          <StoryAnalysis result={scoreResult} />

          {/* Tara's LLM feedback in human language */}
          <TaraFeedbackBox targetText={fullText} result={scoreResult} />

          {/* Full ScoreCard with phoneme breakdown */}
          <ScoreCard result={scoreResult} onRetry={handleRetry} />
        </>
      )}
    </div>
  )
}

// ── Punctuation rules tab ─────────────────────────────────────────────────────
const PUNCT = [
  { symbol: '.', name: 'Full Stop', emoji: '⏹️', rule: 'Stop and take a breath.', hindi: 'पूरी तरह रुको और सांस लो।', example: 'She eats it. It is sweet.' },
  { symbol: ',', name: 'Comma', emoji: '⏸️', rule: 'Tiny pause — then keep going.', hindi: 'छोटी सांस — फिर आगे पढ़ो।', example: 'I like apples, mangoes, and bananas.' },
  { symbol: '?', name: 'Question Mark', emoji: '❓', rule: 'Voice goes UP at the end!', hindi: 'आखिर में आवाज़ ऊपर जाती है!', example: 'Do you like apples? Is it red?' },
  { symbol: '!', name: 'Exclamation', emoji: '❗', rule: 'Say with energy and surprise!', hindi: 'जोश और हैरानी से बोलो!', example: 'What a big apple! I love it!' },
  { symbol: '"..."', name: 'Speech Marks', emoji: '💬', rule: 'Pretend you are that person!', hindi: 'वो इंसान बन जाओ!', example: 'Riya said, "I want an apple!"' },
]

function PunctCard({ rule, isOpen, onToggle }: { rule: typeof PUNCT[0]; isOpen: boolean; onToggle: () => void }) {
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)
  return (
    <div style={{ background: 'rgba(0,0,0,0.25)', borderRadius: 16, marginBottom: 10, overflow: 'hidden' }}>
      <button onClick={onToggle} style={{ width: '100%', padding: '14px 18px', background: 'transparent', border: 'none', color: 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left' }}>
        <span style={{ fontSize: '1.8rem' }}>{rule.emoji}</span>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700 }}>{rule.name}</div>
          <div style={{ color: '#56CCF2', fontFamily: 'monospace', fontSize: '1.1rem' }}>{rule.symbol}</div>
        </div>
        <span style={{ color: 'rgba(255,255,255,0.5)' }}>{isOpen ? '▲' : '▼'}</span>
      </button>
      {isOpen && (
        <div style={{ padding: '0 18px 18px' }}>
          <div style={{ background: 'rgba(102,126,234,0.2)', borderRadius: 10, padding: '10px 14px', marginBottom: 10 }}>
            <div style={{ fontWeight: 700, marginBottom: 4 }}>{rule.rule}</div>
            <div style={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.9rem' }}>{rule.hindi}</div>
          </div>
          <div style={{ fontStyle: 'italic', marginBottom: 12, lineHeight: 1.6 }}>"{rule.example}"</div>
          <HearButton text={rule.example} mode="slow" label="🔊 Hear example" style={{ marginBottom: 8 }} />
          {!scoreResult
            ? <MicButton targetText={rule.example} level={5} onScore={setScoreResult} />
            : <ScoreCard result={scoreResult} onRetry={() => setScoreResult(null)} />
          }
        </div>
      )}
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────
export default function Level5Stories() {
  const [stories, setStories] = useState<Story[]>([])
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState<'stories' | 'rules'>('stories')
  const [selected, setSelected] = useState<Story | null>(null)
  const [openPunct, setOpenPunct] = useState<number | null>(null)

  useEffect(() => {
    getStories().then(data => { setStories(data); setLoading(false) })
  }, [])

  const tabStyle = (active: boolean): React.CSSProperties => ({
    flex: 1, padding: '10px 0', border: 'none', borderRadius: 10, cursor: 'pointer',
    fontWeight: 700, fontSize: '0.95rem',
    background: active ? 'rgba(102,126,234,0.5)' : 'rgba(255,255,255,0.08)',
    color: active ? 'white' : 'rgba(255,255,255,0.6)',
  })

  if (loading) {
    return <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>📖 Loading stories...</div>
  }

  return (
    <div>
      <div style={{ display: 'flex', gap: 8, marginBottom: 18 }}>
        <button style={tabStyle(tab === 'stories')} onClick={() => { setTab('stories'); setSelected(null) }}>📖 Stories</button>
        <button style={tabStyle(tab === 'rules')} onClick={() => { setTab('rules'); setSelected(null) }}>📝 Punctuation</button>
      </div>

      {tab === 'stories' && (
        selected
          ? <StoryReader story={selected} onBack={() => setSelected(null)} />
          : <StoryGrid stories={stories} onSelect={setSelected} />
      )}

      {tab === 'rules' && (
        <div>
          <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem', marginBottom: 14 }}>
            Tap a punctuation mark to learn how to read it:
          </div>
          {PUNCT.map((rule, i) => (
            <PunctCard key={rule.symbol} rule={rule} isOpen={openPunct === i} onToggle={() => setOpenPunct(openPunct === i ? null : i)} />
          ))}
        </div>
      )}
    </div>
  )
}
