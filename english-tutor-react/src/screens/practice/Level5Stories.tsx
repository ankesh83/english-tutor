import React, { useEffect, useState } from 'react'
import { getCurriculumLevel, CurriculumItem, AssessResult } from '../../api/client'
import { useAuthContext } from '../../context/AuthContext'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'
import ScoreCard from '../../components/ScoreCard'

const PUNCT = [
  {
    symbol: '.', name: 'Full Stop', emoji: '⏹️',
    rule: 'Stop and take a breath.',
    hindi: 'पूरी तरह रुको और सांस लो।',
    example: 'Riya has an apple. She eats it. It is sweet.',
  },
  {
    symbol: ',', name: 'Comma', emoji: '⏸️',
    rule: 'Tiny pause — then keep going.',
    hindi: 'छोटी सांस — फिर आगे पढ़ो।',
    example: 'I like apples, mangoes, and bananas.',
  },
  {
    symbol: '?', name: 'Question Mark', emoji: '❓',
    rule: 'Voice goes UP at the end!',
    hindi: 'आखिर में आवाज़ ऊपर जाती है!',
    example: 'Do you like apples? Is it red?',
  },
  {
    symbol: '!', name: 'Exclamation', emoji: '❗',
    rule: 'Say with energy and surprise!',
    hindi: 'जोश और हैरानी से बोलो!',
    example: 'What a big apple! I love it!',
  },
  {
    symbol: '"..."', name: 'Speech Marks', emoji: '💬',
    rule: 'Pretend you are that person!',
    hindi: 'वो इंसान बन जाओ!',
    example: 'Riya said, "I want an apple!"',
  },
]

type Tab = 'stories' | 'rules'

interface StoryViewProps {
  item: CurriculumItem
  onBack: () => void
}

function StoryView({ item, onBack }: StoryViewProps) {
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)

  const handleScore = (result: AssessResult) => setScoreResult(result)
  const handleRetry = () => setScoreResult(null)

  return (
    <div>
      <button
        onClick={onBack}
        style={{
          background: 'transparent', border: '1.5px solid rgba(255,255,255,0.3)',
          color: 'white', borderRadius: 10, padding: '6px 14px', cursor: 'pointer',
          fontSize: '0.9rem', marginBottom: 16,
        }}
      >
        ← Back to Stories
      </button>

      <div style={{ background: 'rgba(0,0,0,0.25)', borderRadius: 16, padding: '20px', marginBottom: 12 }}>
        <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.5)', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 8 }}>
          📖 Story Title
        </div>
        <div style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: 8 }}>{item.text}</div>
        {item.hindi_hint && (
          <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem' }}>{item.hindi_hint}</div>
        )}
      </div>

      <div style={{ background: 'rgba(102,126,234,0.15)', borderRadius: 12, padding: '12px 16px', marginBottom: 14, fontSize: '0.9rem' }}>
        📣 <strong>Read this story aloud!</strong> Speak clearly and at a steady pace. Tara will score your fluency.
      </div>

      <HearButton text={item.text} mode="slow" label="🔊 Hear the title first" style={{ marginBottom: 10 }} />

      {!scoreResult ? (
        <MicButton targetText={item.text} level={5} onScore={handleScore} />
      ) : (
        <ScoreCard result={scoreResult} onRetry={handleRetry} />
      )}
    </div>
  )
}

interface PunctCardProps {
  rule: typeof PUNCT[0]
  isOpen: boolean
  onToggle: () => void
}

function PunctCard({ rule, isOpen, onToggle }: PunctCardProps) {
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)

  return (
    <div style={{ background: 'rgba(0,0,0,0.25)', borderRadius: 16, marginBottom: 10, overflow: 'hidden' }}>
      <button
        onClick={onToggle}
        style={{
          width: '100%', padding: '14px 18px', background: 'transparent', border: 'none',
          color: 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left',
        }}
      >
        <span style={{ fontSize: '1.8rem' }}>{rule.emoji}</span>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: '1rem' }}>{rule.name}</div>
          <div style={{ fontSize: '1.1rem', color: '#56CCF2', fontFamily: 'monospace' }}>{rule.symbol}</div>
        </div>
        <span style={{ color: 'rgba(255,255,255,0.5)' }}>{isOpen ? '▲' : '▼'}</span>
      </button>

      {isOpen && (
        <div style={{ padding: '0 18px 18px' }}>
          <div style={{ background: 'rgba(102,126,234,0.2)', borderRadius: 10, padding: '10px 14px', marginBottom: 10 }}>
            <div style={{ fontWeight: 700, marginBottom: 4 }}>{rule.rule}</div>
            <div style={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.9rem' }}>{rule.hindi}</div>
          </div>
          <div style={{ fontStyle: 'italic', color: 'rgba(255,255,255,0.85)', marginBottom: 12, lineHeight: 1.6 }}>
            "{rule.example}"
          </div>
          <HearButton text={rule.example} mode="slow" label="🔊 Hear the example" style={{ marginBottom: 8 }} />
          {!scoreResult ? (
            <MicButton targetText={rule.example} level={5} onScore={setScoreResult} />
          ) : (
            <ScoreCard result={scoreResult} onRetry={() => setScoreResult(null)} />
          )}
        </div>
      )}
    </div>
  )
}

export default function Level5Stories() {
  const { token } = useAuthContext()
  const [items, setItems] = useState<CurriculumItem[]>([])
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState<Tab>('stories')
  const [selectedItem, setSelectedItem] = useState<CurriculumItem | null>(null)
  const [openPunct, setOpenPunct] = useState<number | null>(null)

  useEffect(() => {
    getCurriculumLevel(5, token ?? '').then((data) => {
      setItems(data)
      setLoading(false)
    })
  }, [token])

  const tabStyle = (active: boolean): React.CSSProperties => ({
    flex: 1, padding: '10px 0', border: 'none', borderRadius: 10, cursor: 'pointer',
    fontWeight: 700, fontSize: '0.95rem', transition: 'all 0.2s',
    background: active ? 'rgba(102,126,234,0.5)' : 'rgba(255,255,255,0.08)',
    color: active ? 'white' : 'rgba(255,255,255,0.6)',
  })

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>
        📖 Loading stories...
      </div>
    )
  }

  return (
    <div>
      {/* Tab bar */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 18 }}>
        <button style={tabStyle(tab === 'stories')} onClick={() => { setTab('stories'); setSelectedItem(null) }}>
          📖 Stories
        </button>
        <button style={tabStyle(tab === 'rules')} onClick={() => { setTab('rules'); setSelectedItem(null) }}>
          📝 Reading Rules
        </button>
      </div>

      {tab === 'stories' && (
        selectedItem ? (
          <StoryView item={selectedItem} onBack={() => setSelectedItem(null)} />
        ) : (
          <div>
            <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem', marginBottom: 14 }}>
              Choose a story to read aloud:
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }}>
              {items.map((item) => (
                <button
                  key={item.id}
                  onClick={() => setSelectedItem(item)}
                  style={{
                    background: 'rgba(0,0,0,0.3)', border: '1.5px solid rgba(255,255,255,0.15)',
                    borderRadius: 16, padding: '16px 12px', cursor: 'pointer', color: 'white',
                    textAlign: 'center', transition: 'border-color 0.2s',
                  }}
                  onMouseEnter={e => (e.currentTarget.style.borderColor = 'rgba(102,126,234,0.7)')}
                  onMouseLeave={e => (e.currentTarget.style.borderColor = 'rgba(255,255,255,0.15)')}
                >
                  <div style={{ fontSize: '2rem', marginBottom: 8 }}>📖</div>
                  <div style={{ fontWeight: 700, fontSize: '0.95rem', lineHeight: 1.3 }}>{item.text}</div>
                  {item.hindi_hint && (
                    <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.5)', marginTop: 4 }}>{item.hindi_hint}</div>
                  )}
                </button>
              ))}
            </div>
            {items.length === 0 && (
              <div style={{ textAlign: 'center', color: 'rgba(255,255,255,0.5)', padding: 20 }}>
                No stories found for this level.
              </div>
            )}
          </div>
        )
      )}

      {tab === 'rules' && (
        <div>
          <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem', marginBottom: 14 }}>
            Tap a punctuation mark to learn how to read it:
          </div>
          {PUNCT.map((rule, i) => (
            <PunctCard
              key={rule.symbol}
              rule={rule}
              isOpen={openPunct === i}
              onToggle={() => setOpenPunct(openPunct === i ? null : i)}
            />
          ))}
        </div>
      )}
    </div>
  )
}
