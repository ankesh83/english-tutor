import React, { useEffect, useState } from 'react'
import { getStories, Story, StorySentence, AssessResult } from '../../api/client'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'
import ScoreCard from '../../components/ScoreCard'

// ── Punctuation rules ─────────────────────────────────────────────────────────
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

// ── Highlight focus word in a sentence ───────────────────────────────────────
function HighlightedSentence({ text, focusWord }: { text: string; focusWord: string }) {
  if (!focusWord) return <span>{text}</span>
  const regex = new RegExp(`(${focusWord})`, 'gi')
  const parts = text.split(regex)
  return (
    <span>
      {parts.map((part, i) =>
        part.toLowerCase() === focusWord.toLowerCase() ? (
          <span key={i} style={{ color: '#FFD700', fontWeight: 700, textDecoration: 'underline' }}>
            {part}
          </span>
        ) : (
          <span key={i}>{part}</span>
        )
      )}
    </span>
  )
}

// ── Pause indicator based on punctuation ────────────────────────────────────
function PauseHint({ pauseAfter }: { pauseAfter: string }) {
  if (pauseAfter === 'comma') return (
    <span style={{ fontSize: '0.75rem', background: 'rgba(255,165,0,0.2)', color: '#FFA500', borderRadius: 6, padding: '2px 8px', marginLeft: 8 }}>
      ⏸️ small pause
    </span>
  )
  if (pauseAfter === 'sentence') return (
    <span style={{ fontSize: '0.75rem', background: 'rgba(86,204,242,0.2)', color: '#56CCF2', borderRadius: 6, padding: '2px 8px', marginLeft: 8 }}>
      ⏹️ full stop
    </span>
  )
  return null
}

// ── Single sentence practice view ────────────────────────────────────────────
interface SentencePracticeProps {
  sentence: StorySentence
  sentenceIndex: number
  totalSentences: number
  onNext: () => void
  onPrev: () => void
}

function SentencePractice({ sentence, sentenceIndex, totalSentences, onNext, onPrev }: SentencePracticeProps) {
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)
  const [key, setKey] = useState(0)

  const handleScore = (result: AssessResult) => setScoreResult(result)
  const handleRetry = () => { setScoreResult(null); setKey(k => k + 1) }

  return (
    <div>
      {/* Progress bar */}
      <div style={{ marginBottom: 12 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'rgba(255,255,255,0.5)', marginBottom: 4 }}>
          <span>Sentence {sentenceIndex + 1} of {totalSentences}</span>
          <span>{Math.round(((sentenceIndex + 1) / totalSentences) * 100)}%</span>
        </div>
        <div style={{ height: 4, background: 'rgba(255,255,255,0.1)', borderRadius: 4 }}>
          <div style={{
            height: '100%', borderRadius: 4,
            width: `${((sentenceIndex + 1) / totalSentences) * 100}%`,
            background: 'linear-gradient(90deg,#667eea,#764ba2)',
            transition: 'width 0.3s',
          }} />
        </div>
      </div>

      {/* Sentence display */}
      <div style={{
        background: 'rgba(0,0,0,0.3)', borderRadius: 16, padding: '20px',
        marginBottom: 12, textAlign: 'center',
      }}>
        <div style={{ fontSize: '1.35rem', lineHeight: 1.7, fontWeight: 600, letterSpacing: 0.3 }}>
          <HighlightedSentence text={sentence.text} focusWord={sentence.focus_word} />
        </div>
        <div style={{ marginTop: 8 }}>
          <PauseHint pauseAfter={sentence.pause_after} />
        </div>
      </div>

      {/* Hindi context */}
      {sentence.hindi_context && (
        <div style={{ background: 'rgba(102,126,234,0.1)', borderRadius: 10, padding: '8px 14px', marginBottom: 12, fontSize: '0.9rem', color: 'rgba(255,255,255,0.7)' }}>
          🇮🇳 {sentence.hindi_context}
        </div>
      )}

      {/* Hear it */}
      <HearButton text={sentence.text} mode="slow" label="🔊 Hear it slowly" style={{ marginBottom: 10 }} />

      {/* Mic / score */}
      {!scoreResult ? (
        <MicButton key={key} targetText={sentence.text} level={5} onScore={handleScore} />
      ) : (
        <div>
          <ScoreCard result={scoreResult} onRetry={handleRetry} />
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginTop: 12 }}>
            <button
              onClick={handleRetry}
              style={{ padding: '12px 0', borderRadius: 12, border: '1.5px solid rgba(255,255,255,0.2)', background: 'transparent', color: 'white', fontWeight: 700, cursor: 'pointer' }}
            >
              🔄 Try Again
            </button>
            <button
              onClick={onNext}
              style={{ padding: '12px 0', borderRadius: 12, border: 'none', background: 'linear-gradient(135deg,#667eea,#764ba2)', color: 'white', fontWeight: 700, cursor: 'pointer' }}
            >
              {sentenceIndex + 1 < totalSentences ? 'Next →' : '✅ Done!'}
            </button>
          </div>
        </div>
      )}

      {/* Nav arrows (prev always visible, next only after scoring) */}
      {!scoreResult && (
        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 14 }}>
          <button
            onClick={onPrev}
            disabled={sentenceIndex === 0}
            style={{
              background: 'transparent', border: '1.5px solid rgba(255,255,255,0.2)',
              color: 'white', borderRadius: 10, padding: '8px 16px', cursor: sentenceIndex === 0 ? 'not-allowed' : 'pointer',
              opacity: sentenceIndex === 0 ? 0.3 : 1, fontSize: '0.9rem',
            }}
          >
            ← Prev
          </button>
          <button
            onClick={onNext}
            style={{
              background: 'transparent', border: '1.5px solid rgba(255,255,255,0.2)',
              color: 'rgba(255,255,255,0.6)', borderRadius: 10, padding: '8px 16px', cursor: 'pointer', fontSize: '0.9rem',
            }}
          >
            Skip →
          </button>
        </div>
      )}
    </div>
  )
}

// ── Full story reader ─────────────────────────────────────────────────────────
interface StoryReaderProps {
  story: Story
  onBack: () => void
}

function StoryReader({ story, onBack }: StoryReaderProps) {
  const [currentIndex, setCurrentIndex] = useState(0)
  const [completed, setCompleted] = useState(false)

  const handleNext = () => {
    if (currentIndex + 1 >= story.sentences.length) {
      setCompleted(true)
    } else {
      setCurrentIndex(i => i + 1)
    }
  }

  const handlePrev = () => {
    if (currentIndex > 0) setCurrentIndex(i => i - 1)
  }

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
          <div style={{ fontWeight: 700, fontSize: '1rem' }}>{story.image} {story.title}</div>
          <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.5)' }}>{story.sentence_count} sentences · {story.theme}</div>
        </div>
      </div>

      {completed ? (
        <div style={{ textAlign: 'center', padding: '40px 20px' }}>
          <div style={{ fontSize: '3rem', marginBottom: 12 }}>🎉</div>
          <div style={{ fontSize: '1.3rem', fontWeight: 700, marginBottom: 8 }}>Story Complete!</div>
          <div style={{ color: 'rgba(255,255,255,0.6)', marginBottom: 24 }}>You read all {story.sentence_count} sentences of "{story.title}"!</div>
          <button
            onClick={onBack}
            style={{ padding: '12px 32px', borderRadius: 12, border: 'none', background: 'linear-gradient(135deg,#667eea,#764ba2)', color: 'white', fontWeight: 700, cursor: 'pointer', fontSize: '1rem' }}
          >
            ← Try Another Story
          </button>
        </div>
      ) : (
        <SentencePractice
          key={currentIndex}
          sentence={story.sentences[currentIndex]}
          sentenceIndex={currentIndex}
          totalSentences={story.sentences.length}
          onNext={handleNext}
          onPrev={handlePrev}
        />
      )}
    </div>
  )
}

// ── Story card grid ───────────────────────────────────────────────────────────
const DIFFICULTY_LABELS: Record<number, { label: string; color: string }> = {
  1: { label: 'Easy', color: '#4CAF50' },
  2: { label: 'Medium', color: '#FF9800' },
  3: { label: 'Hard', color: '#F44336' },
}

function StoryGrid({ stories, onSelect }: { stories: Story[]; onSelect: (s: Story) => void }) {
  return (
    <div>
      <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem', marginBottom: 14 }}>
        Choose a story — read it one sentence at a time:
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }}>
        {stories.map((story) => {
          const diff = DIFFICULTY_LABELS[story.difficulty] ?? { label: 'Medium', color: '#FF9800' }
          return (
            <button
              key={story.id}
              onClick={() => onSelect(story)}
              style={{
                background: 'rgba(0,0,0,0.3)', border: '1.5px solid rgba(255,255,255,0.15)',
                borderRadius: 16, padding: '16px 12px', cursor: 'pointer', color: 'white',
                textAlign: 'center', transition: 'border-color 0.2s',
              }}
              onMouseEnter={e => (e.currentTarget.style.borderColor = 'rgba(102,126,234,0.7)')}
              onMouseLeave={e => (e.currentTarget.style.borderColor = 'rgba(255,255,255,0.15)')}
            >
              <div style={{ fontSize: '2.2rem', marginBottom: 8 }}>{story.image}</div>
              <div style={{ fontWeight: 700, fontSize: '0.95rem', lineHeight: 1.3, marginBottom: 6 }}>{story.title}</div>
              <div style={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.4)', marginBottom: 4 }}>
                {story.sentence_count} sentences
              </div>
              <span style={{ fontSize: '0.7rem', background: `${diff.color}33`, color: diff.color, borderRadius: 6, padding: '2px 8px' }}>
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

// ── Punctuation rules tab ─────────────────────────────────────────────────────
function PunctCard({ rule, isOpen, onToggle }: { rule: typeof PUNCT[0]; isOpen: boolean; onToggle: () => void }) {
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)
  return (
    <div style={{ background: 'rgba(0,0,0,0.25)', borderRadius: 16, marginBottom: 10, overflow: 'hidden' }}>
      <button
        onClick={onToggle}
        style={{ width: '100%', padding: '14px 18px', background: 'transparent', border: 'none', color: 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left' }}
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

// ── Main Level 5 component ────────────────────────────────────────────────────
export default function Level5Stories() {
  const [stories, setStories] = useState<Story[]>([])
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState<Tab>('stories')
  const [selectedStory, setSelectedStory] = useState<Story | null>(null)
  const [openPunct, setOpenPunct] = useState<number | null>(null)

  useEffect(() => {
    getStories().then((data) => {
      setStories(data)
      setLoading(false)
    })
  }, [])

  const tabStyle = (active: boolean): React.CSSProperties => ({
    flex: 1, padding: '10px 0', border: 'none', borderRadius: 10, cursor: 'pointer',
    fontWeight: 700, fontSize: '0.95rem', transition: 'all 0.2s',
    background: active ? 'rgba(102,126,234,0.5)' : 'rgba(255,255,255,0.08)',
    color: active ? 'white' : 'rgba(255,255,255,0.6)',
  })

  if (loading) {
    return <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>📖 Loading stories...</div>
  }

  return (
    <div>
      <div style={{ display: 'flex', gap: 8, marginBottom: 18 }}>
        <button style={tabStyle(tab === 'stories')} onClick={() => { setTab('stories'); setSelectedStory(null) }}>
          📖 Stories
        </button>
        <button style={tabStyle(tab === 'rules')} onClick={() => { setTab('rules'); setSelectedStory(null) }}>
          📝 Punctuation Rules
        </button>
      </div>

      {tab === 'stories' && (
        selectedStory
          ? <StoryReader story={selectedStory} onBack={() => setSelectedStory(null)} />
          : <StoryGrid stories={stories} onSelect={setSelectedStory} />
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
