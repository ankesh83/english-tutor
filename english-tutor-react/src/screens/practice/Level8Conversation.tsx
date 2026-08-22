import React, { useEffect, useState, useRef } from 'react'
import { getCurriculumLevel, CurriculumItem, conversationTurn, ConversationTurn, transcribeAudio, AssessResult } from '../../api/client'
import { useAuthContext } from '../../context/AuthContext'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'

interface Message {
  role: 'tara' | 'user'
  text: string
  score?: number
  suggestion?: string
}

interface ConversationViewProps {
  item: CurriculumItem
  onBack: () => void
}

function ConversationView({ item, onBack }: ConversationViewProps) {
  const { user } = useAuthContext()
  const [messages, setMessages] = useState<Message[]>([
    { role: 'tara', text: `Hi! I'm Tara. Let's practise: "${item.text}". Say anything to start! 😊` },
  ])
  const [turnNumber, setTurnNumber] = useState(1)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Build history for the API
  const buildHistory = () =>
    messages.map(m => ({ role: m.role === 'tara' ? 'assistant' : 'user', content: m.text }))

  const handleScore = async (result: AssessResult, audioBlob?: Blob) => {
    if (!user) return

    // Whisper transcription gives what child actually said
    // (result.transcribed is Azure's reference-matched text, not reliable for free speech)
    let actualText = result.transcribed || ''
    if (audioBlob) {
      const whisperText = await transcribeAudio(audioBlob)
      if (whisperText) actualText = whisperText
    }
    if (!actualText) actualText = '(unclear)'

    const userMsg: Message = {
      role: 'user',
      text: actualText,
      score: result.phoneme_score,
    }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)
    setError('')

    const turn = await conversationTurn(
      String(item.id),
      turnNumber,
      buildHistory(),
      user.user_id,
      null,        // no raw audio
      actualText,  // what the child actually said (Whisper transcription)
    )

    setLoading(false)

    if (turn) {
      const taraMsg: Message = {
        role: 'tara',
        text: turn.tara_response,
        suggestion: turn.suggestion || undefined,
      }
      setMessages(prev => [...prev, taraMsg])
      setTurnNumber(n => n + 1)
    } else {
      setError('⚠️ Could not reach Tara. Is the backend running?')
    }
  }

  const lastMessage = messages[messages.length - 1]
  const taraIsLast = lastMessage?.role === 'tara'

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Back button + title */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 14 }}>
        <button
          onClick={onBack}
          style={{
            background: 'transparent', border: '1.5px solid rgba(255,255,255,0.3)',
            color: 'white', borderRadius: 10, padding: '6px 14px', cursor: 'pointer', fontSize: '0.9rem',
          }}
        >
          ← Back
        </button>
        <div style={{ fontWeight: 700, fontSize: '1rem' }}>{item.text}</div>
      </div>

      {/* Chat messages */}
      <div style={{
        flex: 1, overflowY: 'auto', marginBottom: 14,
        display: 'flex', flexDirection: 'column', gap: 10,
        maxHeight: '55vh', paddingRight: 4,
      }}>
        {messages.map((msg, i) => (
          <div key={i} style={{ display: 'flex', justifyContent: msg.role === 'tara' ? 'flex-start' : 'flex-end' }}>
            <div style={{
              maxWidth: '80%', borderRadius: 14,
              padding: '10px 14px',
              background: msg.role === 'tara'
                ? 'rgba(86,204,242,0.15)'
                : 'rgba(102,126,234,0.25)',
              border: msg.role === 'tara'
                ? '1px solid rgba(86,204,242,0.3)'
                : '1px solid rgba(102,126,234,0.4)',
            }}>
              {msg.role === 'tara' && (
                <div style={{ fontSize: '0.7rem', color: '#56CCF2', fontWeight: 700, marginBottom: 4 }}>🤖 Tara</div>
              )}
              <div style={{ fontSize: '0.95rem', lineHeight: 1.5 }}>{msg.text}</div>

              {/* Score badge for user messages */}
              {msg.role === 'user' && msg.score !== undefined && (
                <div style={{ marginTop: 6, fontSize: '0.8rem', color: msg.score >= 80 ? '#4CAF50' : msg.score >= 60 ? '#FF9800' : '#F44336' }}>
                  Score: {msg.score.toFixed(0)}% {msg.score >= 80 ? '⭐⭐⭐' : msg.score >= 60 ? '⭐⭐' : '⭐'}
                </div>
              )}

              {/* Suggestion for Tara messages */}
              {msg.role === 'tara' && msg.suggestion && (
                <div style={{ marginTop: 8, fontSize: '0.82rem', color: 'rgba(255,255,255,0.6)', fontStyle: 'italic' }}>
                  💡 {msg.suggestion}
                </div>
              )}

              {/* HearButton for Tara's messages */}
              {msg.role === 'tara' && (
                <div style={{ marginTop: 8 }}>
                  <HearButton
                    text={msg.text}
                    mode="normal"
                    label="🔊 Hear Tara"
                    style={{ padding: '6px 10px', fontSize: '0.8rem', marginBottom: 0 }}
                  />
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
            <div style={{
              background: 'rgba(86,204,242,0.1)', border: '1px solid rgba(86,204,242,0.2)',
              borderRadius: 14, padding: '10px 16px', color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem',
            }}>
              🤖 Tara is thinking...
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Error */}
      {error && (
        <div style={{
          background: 'rgba(244,67,54,0.2)', borderRadius: 8, padding: '8px 12px',
          marginBottom: 8, fontSize: '0.85rem', color: '#ffcdd2',
        }}>
          {error}
        </div>
      )}

      {/* Mic input — only show when Tara just spoke.
          key={turnNumber} resets MicButton state each turn — prevents double-submit */}
      {taraIsLast && !loading && (
        <MicButton
          key={turnNumber}
          targetText={lastMessage.text}
          level={8}
          onScore={handleScore}
        />
      )}

      {/* Turn counter */}
      <div style={{ textAlign: 'center', marginTop: 8, fontSize: '0.75rem', color: 'rgba(255,255,255,0.35)' }}>
        Turn {turnNumber} · Tap the mic to reply
      </div>
    </div>
  )
}

interface ScenarioGridProps {
  items: CurriculumItem[]
  onSelect: (item: CurriculumItem) => void
}

function ScenarioGrid({ items, onSelect }: ScenarioGridProps) {
  const ICONS = ['🛒', '🏫', '🏥', '🍽️', '✈️', '🏦', '📞', '🎉', '🚌', '🤝']

  return (
    <div>
      <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem', marginBottom: 14 }}>
        Choose a conversation scenario to practise:
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }}>
        {items.map((item, i) => (
          <button
            key={item.id}
            onClick={() => onSelect(item)}
            style={{
              background: 'rgba(0,0,0,0.3)', border: '1.5px solid rgba(255,255,255,0.15)',
              borderRadius: 16, padding: '18px 12px', cursor: 'pointer', color: 'white',
              textAlign: 'center', transition: 'border-color 0.2s, transform 0.15s',
            }}
            onMouseEnter={e => {
              e.currentTarget.style.borderColor = 'rgba(102,126,234,0.7)'
              e.currentTarget.style.transform = 'scale(1.03)'
            }}
            onMouseLeave={e => {
              e.currentTarget.style.borderColor = 'rgba(255,255,255,0.15)'
              e.currentTarget.style.transform = 'scale(1)'
            }}
          >
            <div style={{ fontSize: '2.2rem', marginBottom: 8 }}>{ICONS[i % ICONS.length]}</div>
            <div style={{ fontWeight: 700, fontSize: '0.95rem', lineHeight: 1.3 }}>{item.text}</div>
            {item.hindi_hint && (
              <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.5)', marginTop: 5 }}>
                {item.hindi_hint}
              </div>
            )}
          </button>
        ))}
      </div>

      {items.length === 0 && (
        <div style={{ textAlign: 'center', color: 'rgba(255,255,255,0.5)', padding: 20 }}>
          No scenarios found for this level.
        </div>
      )}
    </div>
  )
}

export default function Level8Conversation() {
  const { token } = useAuthContext()
  const [items, setItems] = useState<CurriculumItem[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedItem, setSelectedItem] = useState<CurriculumItem | null>(null)

  useEffect(() => {
    getCurriculumLevel(8, token ?? '').then((data) => {
      setItems(data)
      setLoading(false)
    })
  }, [token])

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>
        🏆 Loading scenarios...
      </div>
    )
  }

  if (selectedItem) {
    return <ConversationView item={selectedItem} onBack={() => setSelectedItem(null)} />
  }

  return (
    <div>
      <div style={{
        background: 'rgba(118,75,162,0.2)', border: '1px solid rgba(118,75,162,0.4)',
        borderRadius: 12, padding: '12px 16px', marginBottom: 18, fontSize: '0.9rem', lineHeight: 1.5,
      }}>
        🏆 <strong>Advanced Conversations</strong> — Practise real-life English conversations with Tara. Speak your replies and get instant feedback.
      </div>

      <ScenarioGrid items={items} onSelect={setSelectedItem} />
    </div>
  )
}
