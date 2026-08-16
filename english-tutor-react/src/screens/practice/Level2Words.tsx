import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthContext } from '../../context/AuthContext'
import { getCurriculumLevel, AssessResult, CurriculumItem } from '../../api/client'
import PronunciationGuide from '../../components/PronunciationGuide'
import HearButton from '../../components/HearButton'
import MicButton from '../../components/MicButton'
import ScoreCard from '../../components/ScoreCard'

// Letter-to-emoji lookup derived from level2_words.json data.
// The DB stores only text (word), ipa, hindi_hint, tags (["word","letter_A"]).
// We extract the letter from tags to show the "A for Apple" heading.
function getLetterFromTags(tags: string[]): string {
  const letterTag = tags.find(t => t.startsWith('letter_'))
  return letterTag ? letterTag.replace('letter_', '') : ''
}

export default function Level2Words() {
  const { token, user } = useAuthContext()
  const navigate = useNavigate()
  const [items, setItems] = useState<CurriculumItem[]>([])
  const [idx, setIdx] = useState(0)
  const [score, setScore] = useState<AssessResult | null>(null)
  const [loading, setLoading] = useState(true)

  const learnerAge = user?.age ?? 8

  useEffect(() => {
    getCurriculumLevel(2, token ?? '', learnerAge).then(data => {
      setItems(data)
      setLoading(false)
    })
  }, [token, learnerAge])

  const item = items[idx]

  useEffect(() => { setScore(null) }, [idx])

  const goNext = () => { if (idx < items.length - 1) setIdx(i => i + 1) }
  const goPrev = () => { if (idx > 0) setIdx(i => i - 1) }

  if (loading) return <div style={{ padding: 40, textAlign: 'center', fontSize: '2rem' }}>🍎</div>
  if (!item) return <div style={{ padding: 40 }}>No items found. Run setup_db.py first.</div>

  const letter = getLetterFromTags(item.tags ?? [])

  // Build guide item from API fields.
  // The API returns: text (the word), ipa, hindi_hint, tags.
  // hindi_hint contains the pronunciation hint (e.g. "'ऐ-पल' — पहला 'ऐ' छोटा बोलें").
  const guideItem = {
    ipa: item.ipa,
    mouth_tip: item.hindi_hint,
    hindi_hint: item.hindi_hint,
  }

  const cardStyle: React.CSSProperties = {
    background: 'rgba(0,0,0,0.25)', borderRadius: 20, padding: '20px',
    textAlign: 'center', marginBottom: 16,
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
          Level 2
        </span>
      </div>
      <h2 style={{ textAlign: 'center', marginBottom: 20 }}>🍎 A for Apple — Words</h2>

      {/* Word card */}
      <div style={cardStyle}>
        {letter && (
          <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.85rem', marginBottom: 4, letterSpacing: 2, textTransform: 'uppercase' }}>
            {letter} is for…
          </div>
        )}
        <div style={{ fontSize: '4rem', fontWeight: 900, lineHeight: 1 }}>{item.text}</div>
        {item.ipa && (
          <div style={{ marginTop: 8, color: '#56CCF2', fontSize: '1rem', fontStyle: 'italic' }}>
            {item.ipa}
          </div>
        )}
        {item.hindi_hint && (
          <div style={{ marginTop: 8, color: 'rgba(255,255,255,0.7)', fontSize: '0.95rem' }}>
            {item.hindi_hint}
          </div>
        )}
      </div>

      {/* Pronunciation guide */}
      <PronunciationGuide item={guideItem} />

      {/* Hear button */}
      <div style={{ marginBottom: 16 }}>
        <HearButton text={item.text} mode="slow" label={`🔊 Hear "${item.text}" slowly`} />
      </div>

      {/* Mic + score */}
      {!score ? (
        <MicButton targetText={item.text} level={2} onScore={setScore} />
      ) : (
        <ScoreCard result={score} onRetry={() => setScore(null)} onNext={idx < items.length - 1 ? goNext : undefined} />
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
