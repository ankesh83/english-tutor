import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthContext } from '../../context/AuthContext'
import { getCurriculumLevel, AssessResult, CurriculumItem } from '../../api/client'
import PronunciationGuide from '../../components/PronunciationGuide'
import HearButton from '../../components/HearButton'
import MicButton from '../../components/MicButton'
import ScoreCard from '../../components/ScoreCard'

// Tier tab definitions — tag values come from setup_db.py:
// tier["label"].lower().replace(" ", "_")
const TIERS = [
  { tag: 'action_words',   label: '🏃 Action Words' },
  { tag: 'people_&_family', label: '👨‍👩‍👧 People & Family' },
  { tag: 'colors',          label: '🎨 Colors' },
  { tag: 'numbers_1–10',    label: '🔢 Numbers' },
]

function filterByTier(items: CurriculumItem[], tag: string): CurriculumItem[] {
  return items.filter(item => (item.tags ?? []).includes(tag))
}

interface TierPracticeProps {
  items: CurriculumItem[]
}

function TierPractice({ items }: TierPracticeProps) {
  const [idx, setIdx] = useState(0)
  const [score, setScore] = useState<AssessResult | null>(null)

  useEffect(() => {
    setIdx(0)
    setScore(null)
  }, [items])

  useEffect(() => { setScore(null) }, [idx])

  if (items.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: 32, color: 'rgba(255,255,255,0.5)' }}>
        No words found for this category.
      </div>
    )
  }

  const item = items[idx]
  const goNext = () => { if (idx < items.length - 1) setIdx(i => i + 1) }
  const goPrev = () => { if (idx > 0) setIdx(i => i - 1) }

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
    <div>
      {/* Word card */}
      <div style={cardStyle}>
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
        <MicButton targetText={item.text} level={3} onScore={setScore} />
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

export default function Level3Vocab() {
  const { token, user } = useAuthContext()
  const navigate = useNavigate()
  const [allItems, setAllItems] = useState<CurriculumItem[]>([])
  const [activeTab, setActiveTab] = useState(0)
  const [loading, setLoading] = useState(true)

  const learnerAge = user?.age ?? 8

  useEffect(() => {
    getCurriculumLevel(3, token ?? '', learnerAge).then(data => {
      setAllItems(data)
      setLoading(false)
    })
  }, [token, learnerAge])

  const tabItems = filterByTier(allItems, TIERS[activeTab].tag)
  const ageBadge = learnerAge <= 7 ? '🌱' : learnerAge <= 9 ? '🌿' : learnerAge <= 11 ? '🌳' : learnerAge <= 13 ? '🌟' : '🚀'

  const tabStyle = (active: boolean): React.CSSProperties => ({
    flex: 1, padding: '8px 4px', border: 'none', borderRadius: 10, cursor: 'pointer',
    fontWeight: 600, fontSize: '0.8rem', textAlign: 'center', transition: 'all 0.2s',
    background: active ? 'rgba(102,126,234,0.5)' : 'rgba(255,255,255,0.08)',
    color: active ? 'white' : 'rgba(255,255,255,0.6)',
    lineHeight: 1.3,
  })

  if (loading) return <div style={{ padding: 40, textAlign: 'center', fontSize: '2rem' }}>📝</div>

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
          Level 3
        </span>
      </div>
      <h2 style={{ textAlign: 'center', marginBottom: 16 }}>📝 {ageBadge} Words for you</h2>

      {/* Tier tabs */}
      <div style={{ display: 'flex', gap: 6, marginBottom: 20 }}>
        {TIERS.map((tier, i) => (
          <button
            key={tier.tag}
            style={tabStyle(activeTab === i)}
            onClick={() => setActiveTab(i)}
          >
            {tier.label}
          </button>
        ))}
      </div>

      {/* Practice items for active tier */}
      <TierPractice key={activeTab} items={tabItems} />
    </div>
  )
}
