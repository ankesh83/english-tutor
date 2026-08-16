import React, { useEffect, useState } from 'react'
import { getCurriculumLevel, CurriculumItem, AssessResult } from '../../api/client'
import { useAuthContext } from '../../context/AuthContext'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'
import ScoreCard from '../../components/ScoreCard'

interface RuleCardProps {
  item: CurriculumItem
  isOpen: boolean
  onToggle: () => void
}

function RuleCard({ item, isOpen, onToggle }: RuleCardProps) {
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)

  // Use the item text as the example sentence to speak.
  // The hindi_hint field often contains a Hindi explanation.
  const exampleText = item.text
  const hindiHint = item.hindi_hint

  return (
    <div style={{
      background: 'rgba(0,0,0,0.25)', borderRadius: 16, marginBottom: 10, overflow: 'hidden',
      border: isOpen ? '1.5px solid rgba(102,126,234,0.5)' : '1.5px solid transparent',
      transition: 'border-color 0.2s',
    }}>
      <button
        onClick={onToggle}
        style={{
          width: '100%', padding: '14px 18px', background: 'transparent', border: 'none',
          color: 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left',
        }}
      >
        <div style={{
          width: 36, height: 36, borderRadius: '50%', background: 'rgba(102,126,234,0.3)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontWeight: 900, fontSize: '0.9rem', flexShrink: 0,
        }}>
          {item.order_index}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: '1rem', lineHeight: 1.3 }}>{item.text}</div>
          {item.ipa && (
            <div style={{ color: 'rgba(255,255,255,0.45)', fontSize: '0.8rem', fontFamily: 'monospace', marginTop: 2 }}>
              /{item.ipa}/
            </div>
          )}
        </div>
        <span style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.85rem' }}>{isOpen ? '▲' : '▼'}</span>
      </button>

      {isOpen && (
        <div style={{ padding: '0 18px 18px' }}>
          {/* Sentence structure visual */}
          <div style={{ display: 'flex', gap: 6, marginBottom: 14, flexWrap: 'wrap' }}>
            {['Subject', 'Verb', 'Object'].map((slot) => (
              <div
                key={slot}
                style={{
                  flex: 1, minWidth: 80, background: 'rgba(255,255,255,0.08)',
                  border: '1px dashed rgba(255,255,255,0.25)', borderRadius: 10,
                  padding: '8px 0', textAlign: 'center',
                  color: 'rgba(255,255,255,0.6)', fontSize: '0.8rem',
                }}
              >
                {slot}
              </div>
            ))}
          </div>

          {/* Hindi hint */}
          {hindiHint && (
            <div style={{ background: 'rgba(255,215,0,0.1)', borderRadius: 10, padding: '10px 14px', marginBottom: 12, fontSize: '0.9rem' }}>
              💡 <strong>Hindi hint:</strong> <span style={{ color: 'rgba(255,255,255,0.8)' }}>{hindiHint}</span>
            </div>
          )}

          <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.85rem', marginBottom: 10 }}>
            🎤 Now say the example sentence aloud:
          </div>

          <div style={{
            fontStyle: 'italic', fontSize: '1.05rem', fontWeight: 600,
            color: 'white', marginBottom: 12, padding: '10px 14px',
            background: 'rgba(0,0,0,0.2)', borderRadius: 10,
          }}>
            "{exampleText}"
          </div>

          <HearButton text={exampleText} mode="slow" label="🔊 Hear the sentence" style={{ marginBottom: 8 }} />

          {!scoreResult ? (
            <MicButton targetText={exampleText} level={6} onScore={setScoreResult} />
          ) : (
            <ScoreCard result={scoreResult} onRetry={() => setScoreResult(null)} />
          )}
        </div>
      )}
    </div>
  )
}

export default function Level6Grammar() {
  const { token } = useAuthContext()
  const [items, setItems] = useState<CurriculumItem[]>([])
  const [loading, setLoading] = useState(true)
  const [openIdx, setOpenIdx] = useState<number | null>(null)

  useEffect(() => {
    getCurriculumLevel(6, token ?? '').then((data) => {
      setItems(data)
      setLoading(false)
    })
  }, [token])

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>
        🎓 Loading grammar rules...
      </div>
    )
  }

  return (
    <div>
      <div style={{
        background: 'rgba(102,126,234,0.15)', borderRadius: 12, padding: '12px 16px',
        marginBottom: 18, fontSize: '0.9rem', lineHeight: 1.5,
      }}>
        🎓 <strong>Grammar Practice</strong> — Learn sentence structure. Tap a rule to expand it and practise speaking.
      </div>

      {items.map((item, i) => (
        <RuleCard
          key={item.id}
          item={item}
          isOpen={openIdx === i}
          onToggle={() => setOpenIdx(openIdx === i ? null : i)}
        />
      ))}

      {items.length === 0 && (
        <div style={{ textAlign: 'center', color: 'rgba(255,255,255,0.5)', padding: 20 }}>
          No grammar rules found for this level.
        </div>
      )}
    </div>
  )
}
