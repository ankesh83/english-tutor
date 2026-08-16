import React, { useEffect, useState } from 'react'
import { getCurriculumLevel, CurriculumItem, AssessResult } from '../../api/client'
import { useAuthContext } from '../../context/AuthContext'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'
import ScoreCard from '../../components/ScoreCard'

interface PromptCardProps {
  item: CurriculumItem
  index: number
}

function PromptCard({ item, index }: PromptCardProps) {
  const [expanded, setExpanded] = useState(false)
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)

  const handleRetry = () => setScoreResult(null)

  return (
    <div style={{
      background: 'rgba(0,0,0,0.25)', borderRadius: 16, marginBottom: 12,
      border: expanded ? '1.5px solid rgba(102,126,234,0.5)' : '1.5px solid transparent',
      transition: 'border-color 0.2s', overflow: 'hidden',
    }}>
      {/* Header */}
      <button
        onClick={() => { setExpanded(e => !e); setScoreResult(null) }}
        style={{
          width: '100%', padding: '16px 18px', background: 'transparent', border: 'none',
          color: 'white', cursor: 'pointer', display: 'flex', alignItems: 'flex-start', gap: 12, textAlign: 'left',
        }}
      >
        <div style={{
          background: 'linear-gradient(135deg,#667eea,#764ba2)',
          borderRadius: 10, width: 32, height: 32, display: 'flex',
          alignItems: 'center', justifyContent: 'center',
          fontWeight: 900, fontSize: '0.85rem', flexShrink: 0, marginTop: 2,
        }}>
          {index + 1}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: '1rem', lineHeight: 1.4, marginBottom: 4 }}>
            {item.text}
          </div>
          {item.hindi_hint && (
            <div style={{ color: 'rgba(255,255,255,0.55)', fontSize: '0.85rem' }}>
              {item.hindi_hint}
            </div>
          )}
        </div>
        <span style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.85rem', flexShrink: 0 }}>
          {expanded ? '▲' : '▼'}
        </span>
      </button>

      {/* Expanded practice area */}
      {expanded && (
        <div style={{ padding: '0 18px 18px' }}>
          <div style={{ background: 'rgba(102,126,234,0.15)', borderRadius: 10, padding: '12px 14px', marginBottom: 14, fontSize: '0.9rem' }}>
            ✏️ <strong>Your turn!</strong> Say a sentence about this prompt. Speak clearly and in full sentences.
          </div>

          <HearButton
            text={item.text}
            mode="slow"
            label="🔊 Hear the prompt"
            style={{ marginBottom: 10 }}
          />

          {!scoreResult ? (
            <MicButton targetText={item.text} level={7} onScore={setScoreResult} />
          ) : (
            <ScoreCard
              result={scoreResult}
              onRetry={handleRetry}
            />
          )}
        </div>
      )}
    </div>
  )
}

export default function Level7Paragraphs() {
  const { token } = useAuthContext()
  const [items, setItems] = useState<CurriculumItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getCurriculumLevel(7, token ?? '').then((data) => {
      setItems(data)
      setLoading(false)
    })
  }, [token])

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>
        ✏️ Loading prompts...
      </div>
    )
  }

  return (
    <div>
      <div style={{
        background: 'rgba(255,152,0,0.12)', border: '1px solid rgba(255,152,0,0.3)',
        borderRadius: 12, padding: '12px 16px', marginBottom: 18, fontSize: '0.9rem', lineHeight: 1.5,
      }}>
        ✏️ <strong>Write & Speak Sentences</strong> — Read each prompt, then speak your answer aloud. Tara will score your pronunciation.
      </div>

      {items.map((item, i) => (
        <PromptCard key={item.id} item={item} index={i} />
      ))}

      {items.length === 0 && (
        <div style={{ textAlign: 'center', color: 'rgba(255,255,255,0.5)', padding: 20 }}>
          No prompts found for this level.
        </div>
      )}
    </div>
  )
}
