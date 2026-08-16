import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthContext } from '../../context/AuthContext'
import { getCurriculumLevel, AssessResult, CurriculumItem } from '../../api/client'
import HearButton from '../../components/HearButton'
import MicButton from '../../components/MicButton'
import ScoreCard from '../../components/ScoreCard'

export default function Level4Sentences() {
  const { token } = useAuthContext()
  const navigate = useNavigate()
  const [items, setItems] = useState<CurriculumItem[]>([])
  const [idx, setIdx] = useState(0)
  const [score, setScore] = useState<AssessResult | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getCurriculumLevel(4, token ?? '').then(data => {
      setItems(data)
      setLoading(false)
    })
  }, [token])

  const item = items[idx]

  useEffect(() => { setScore(null) }, [idx])

  const goNext = () => { if (idx < items.length - 1) setIdx(i => i + 1) }
  const goPrev = () => { if (idx > 0) setIdx(i => i - 1) }

  if (loading) return <div style={{ padding: 40, textAlign: 'center', fontSize: '2rem' }}>💬</div>
  if (!item) return <div style={{ padding: 40 }}>No items found. Run setup_db.py first.</div>

  // Split the sentence into individual word chips
  const words = item.text.split(/\s+/).filter(Boolean)

  const cardStyle: React.CSSProperties = {
    background: 'rgba(0,0,0,0.25)', borderRadius: 20, padding: '20px',
    marginBottom: 16,
  }

  return (
    <div style={{ minHeight: '100vh', maxWidth: 600, margin: '0 auto', padding: '0 16px 40px' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0', marginBottom: 8 }}>
        <button
          onClick={() => navigate('/dashboard')}
          style={{ background: 'transparent', border: 'none', color: 'rgba(255,255,255,0.7)', cursor: 'pointer', fontSize: '1rem' }}
        >
          ⬅ Dashboard
        </button>
        <span style={{ background: 'rgba(255,255,255,0.15)', borderRadius: 20, padding: '4px 16px', fontSize: '0.85rem', fontWeight: 700 }}>
          Level 4
        </span>
      </div>
      <h2 style={{ textAlign: 'center', marginBottom: 20 }}>💬 Simple Sentences</h2>

      {/* Sentence card */}
      <div style={{ ...cardStyle, textAlign: 'center' }}>
        <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.5)', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 12 }}>
          Read this sentence:
        </div>
        <div style={{ fontSize: '2rem', fontWeight: 800, lineHeight: 1.3, marginBottom: 16 }}>
          {item.text}
        </div>

        {/* Word chips */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, justifyContent: 'center', marginBottom: 12 }}>
          {words.map((word, i) => (
            <span
              key={i}
              style={{
                background: 'rgba(102,126,234,0.25)',
                border: '1px solid rgba(102,126,234,0.5)',
                borderRadius: 20,
                padding: '4px 14px',
                fontSize: '1rem',
                fontWeight: 600,
                color: 'white',
              }}
            >
              {word}
            </span>
          ))}
        </div>

        {/* IPA */}
        {item.ipa && (
          <div style={{ color: '#56CCF2', fontSize: '0.9rem', fontStyle: 'italic', marginBottom: 8 }}>
            {item.ipa}
          </div>
        )}
      </div>

      {/* Hindi hint / translation tip */}
      {item.hindi_hint && (
        <div style={{
          background: 'rgba(102,126,234,0.2)', borderRadius: 12, padding: '10px 16px',
          marginBottom: 14, fontSize: '0.9rem', lineHeight: 1.5,
        }}>
          💡 {item.hindi_hint}
        </div>
      )}

      {/* Hear button for full sentence */}
      <div style={{ marginBottom: 16 }}>
        <HearButton text={item.text} mode="normal" label="🔊 Hear the sentence" />
      </div>
      <div style={{ marginBottom: 16 }}>
        <HearButton text={item.text} mode="slow" label="🐢 Hear slowly" />
      </div>

      {/* Mic + score */}
      {!score ? (
        <MicButton targetText={item.text} level={4} onScore={setScore} />
      ) : (
        <>
          <ScoreCard result={score} onRetry={() => setScore(null)} onNext={idx < items.length - 1 ? goNext : undefined} />
          {/* Completeness info */}
          {score.completeness !== undefined && (
            <div style={{
              background: 'rgba(0,0,0,0.2)', borderRadius: 12, padding: '10px 16px',
              marginTop: 8, fontSize: '0.9rem', color: 'rgba(255,255,255,0.7)',
            }}>
              📊 Completeness: <strong style={{ color: score.completeness >= 80 ? '#4CAF50' : '#FF9800' }}>
                {Math.round(score.completeness)}%
              </strong>
              {score.completeness < 80 && (
                <span> — try to say the full sentence!</span>
              )}
            </div>
          )}
        </>
      )}

      {/* Navigation */}
      <div style={{ display: 'flex', gap: 12, marginTop: 24 }}>
        <button
          onClick={goPrev}
          disabled={idx === 0}
          style={{
            flex: 1, padding: '12px 0', borderRadius: 12,
            border: '1.5px solid rgba(255,255,255,0.3)', background: 'transparent',
            color: idx === 0 ? 'rgba(255,255,255,0.3)' : 'white',
            cursor: idx === 0 ? 'default' : 'pointer', fontWeight: 600,
          }}
        >
          ⬅ Prev
        </button>
        <button
          onClick={goNext}
          disabled={idx === items.length - 1}
          style={{
            flex: 1, padding: '12px 0', borderRadius: 12,
            border: '1.5px solid rgba(255,255,255,0.3)', background: 'transparent',
            color: idx === items.length - 1 ? 'rgba(255,255,255,0.3)' : 'white',
            cursor: idx === items.length - 1 ? 'default' : 'pointer', fontWeight: 600,
          }}
        >
          Next ➡
        </button>
      </div>

      {/* Progress */}
      <div style={{ textAlign: 'center', marginTop: 16, fontSize: '0.85rem', color: 'rgba(255,255,255,0.6)' }}>
        {idx + 1} / {items.length}
      </div>
      <div style={{ textAlign: 'center', marginTop: 6, letterSpacing: 3 }}>
        {items.map((_, i) => (
          <span key={i} style={{ fontSize: '0.6rem' }}>
            {i === idx ? '🔵' : i < idx ? '✅' : '⚪'}{' '}
          </span>
        ))}
      </div>
    </div>
  )
}
