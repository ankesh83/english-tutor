import React, { useEffect, useState } from 'react'
import { getGrammarRules, GrammarRule, AssessResult } from '../../api/client'
import MicButton from '../../components/MicButton'
import HearButton from '../../components/HearButton'
import ScoreCard from '../../components/ScoreCard'

const SLOT_COLORS: Record<string, string> = {
  subject:  '#56CCF2',
  verb:     '#F2994A',
  object:   '#6FCF97',
  adverb:   '#BB6BD9',
  location: '#F2C94C',
}

const SLOT_LABELS: Record<string, string> = {
  subject:  '🧑 Who?',
  verb:     '🏃 Does what?',
  object:   '🎯 What/whom?',
  adverb:   '⚡ How?',
  location: '📍 Where?',
}

interface WordBankProps {
  slot: string
  words: string[]
  selected: string
  onSelect: (w: string) => void
}

function WordBank({ slot, words, selected, onSelect }: WordBankProps) {
  const color = SLOT_COLORS[slot] ?? '#aaa'
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={{ fontSize: '0.78rem', fontWeight: 700, color, marginBottom: 6, textTransform: 'uppercase', letterSpacing: 0.5 }}>
        {SLOT_LABELS[slot] ?? slot}
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
        {words.map(w => (
          <button
            key={w}
            onClick={() => onSelect(selected === w ? '' : w)}
            style={{
              padding: '6px 14px', borderRadius: 20, fontSize: '0.9rem', cursor: 'pointer',
              fontWeight: selected === w ? 700 : 400,
              border: `2px solid ${selected === w ? color : 'rgba(255,255,255,0.15)'}`,
              background: selected === w ? `${color}33` : 'rgba(255,255,255,0.06)',
              color: selected === w ? color : 'rgba(255,255,255,0.8)',
              transition: 'all 0.15s',
            }}
          >
            {w}
          </button>
        ))}
      </div>
    </div>
  )
}

interface SentenceSlotProps {
  slot: string
  value: string
}

function SentenceSlot({ slot, value }: SentenceSlotProps) {
  const color = SLOT_COLORS[slot] ?? '#aaa'
  return (
    <span
      style={{
        display: 'inline-block',
        minWidth: 80, padding: '4px 12px', margin: '0 4px 4px',
        borderRadius: 8, fontSize: '1rem', fontWeight: 700,
        border: `2px solid ${value ? color : 'rgba(255,255,255,0.2)'}`,
        background: value ? `${color}22` : 'transparent',
        color: value ? color : 'rgba(255,255,255,0.3)',
        fontStyle: value ? 'normal' : 'italic',
      }}
    >
      {value || (SLOT_LABELS[slot]?.split(' ')[1] ?? slot)}
    </span>
  )
}

interface RuleCardProps {
  rule: GrammarRule
  isOpen: boolean
  onToggle: () => void
}

function RuleCard({ rule, isOpen, onToggle }: RuleCardProps) {
  const [selections, setSelections] = useState<Record<string, string>>({})
  const [scoreResult, setScoreResult] = useState<AssessResult | null>(null)
  const [micKey, setMicKey] = useState(0)

  const setSlot = (slot: string, word: string) => {
    setSelections(prev => ({ ...prev, [slot]: word }))
    setScoreResult(null)
  }

  const builtSentence = rule.slots.map(s => selections[s] ?? '').join(' ').trim()
  const isComplete = rule.slots.every(s => selections[s])

  const handleRetry = () => { setScoreResult(null); setMicKey(k => k + 1) }
  const handleReset = () => { setSelections({}); setScoreResult(null); setMicKey(k => k + 1) }

  return (
    <div style={{
      background: 'rgba(0,0,0,0.25)', borderRadius: 16, marginBottom: 12, overflow: 'hidden',
      border: isOpen ? '1.5px solid rgba(102,126,234,0.5)' : '1.5px solid transparent',
    }}>
      {/* Header */}
      <button
        onClick={onToggle}
        style={{ width: '100%', padding: '14px 18px', background: 'transparent', border: 'none', color: 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left' }}
      >
        <div style={{ width: 36, height: 36, borderRadius: 10, background: 'rgba(102,126,234,0.3)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
          🧩
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: '1rem' }}>{rule.label}</div>
          <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.82rem', marginTop: 2, fontStyle: 'italic' }}>
            e.g. "{rule.example}"
          </div>
        </div>
        <span style={{ color: 'rgba(255,255,255,0.4)' }}>{isOpen ? '▲' : '▼'}</span>
      </button>

      {isOpen && (
        <div style={{ padding: '0 18px 20px' }}>
          {/* Hindi note */}
          {rule.hindi_note && (
            <div style={{ background: 'rgba(255,215,0,0.1)', borderRadius: 10, padding: '10px 14px', marginBottom: 16, fontSize: '0.88rem', lineHeight: 1.5 }}>
              🇮🇳 {rule.hindi_note}
            </div>
          )}

          {/* Sentence preview */}
          <div style={{ background: 'rgba(0,0,0,0.3)', borderRadius: 12, padding: '14px', marginBottom: 16, textAlign: 'center' }}>
            <div style={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.4)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: 1 }}>
              Build your sentence:
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 4 }}>
              {rule.slots.map(slot => (
                <SentenceSlot key={slot} slot={slot} value={selections[slot] ?? ''} />
              ))}
              {builtSentence && <span style={{ color: 'rgba(255,255,255,0.3)', alignSelf: 'center' }}>.</span>}
            </div>
          </div>

          {/* Word banks */}
          {rule.slots.map(slot => (
            <WordBank
              key={slot}
              slot={slot}
              words={rule.word_bank[slot] ?? []}
              selected={selections[slot] ?? ''}
              onSelect={(w) => setSlot(slot, w)}
            />
          ))}

          {/* Example */}
          <div style={{ background: 'rgba(102,126,234,0.1)', borderRadius: 10, padding: '10px 14px', marginBottom: 14, fontSize: '0.88rem' }}>
            📌 Example: <em>"{rule.example}"</em>
            <div style={{ marginTop: 6 }}>
              <HearButton text={rule.example} mode="slow" label="🔊 Hear example" style={{ padding: '4px 12px', fontSize: '0.8rem', marginBottom: 0 }} />
            </div>
          </div>

          {/* Speak built sentence or example */}
          {isComplete ? (
            <div>
              <div style={{ background: 'rgba(111,207,151,0.15)', borderRadius: 10, padding: '10px 14px', marginBottom: 12, fontSize: '0.9rem' }}>
                ✅ Great! Now say your sentence: <strong>"{builtSentence}."</strong>
              </div>
              <div style={{ display: 'flex', gap: 8, marginBottom: 10 }}>
                <div style={{ flex: 1 }}>
                  <HearButton text={`${builtSentence}.`} mode="slow" label="🔊 Hear it" style={{ marginBottom: 0 }} />
                </div>
                <button onClick={handleReset} style={{ padding: '10px 16px', borderRadius: 12, border: '1.5px solid rgba(255,255,255,0.2)', background: 'transparent', color: 'rgba(255,255,255,0.7)', cursor: 'pointer', fontSize: '0.85rem' }}>
                  🔄 Reset
                </button>
              </div>
              {!scoreResult ? (
                <MicButton key={micKey} targetText={`${builtSentence}.`} level={6} onScore={setScoreResult} />
              ) : (
                <ScoreCard result={scoreResult} onRetry={handleRetry} />
              )}
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '10px 0', color: 'rgba(255,255,255,0.4)', fontSize: '0.88rem' }}>
              👆 Pick one word from each group to build your sentence
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function Level6Grammar() {
  const [rules, setRules] = useState<GrammarRule[]>([])
  const [loading, setLoading] = useState(true)
  const [openIdx, setOpenIdx] = useState<number | null>(0)

  useEffect(() => {
    getGrammarRules().then(data => { setRules(data); setLoading(false) })
  }, [])

  if (loading) {
    return <div style={{ textAlign: 'center', padding: 40, color: 'rgba(255,255,255,0.6)' }}>🎓 Loading grammar game...</div>
  }

  return (
    <div>
      <div style={{ background: 'rgba(102,126,234,0.15)', borderRadius: 12, padding: '12px 16px', marginBottom: 18, fontSize: '0.9rem', lineHeight: 1.5 }}>
        🎓 <strong>Grammar Game</strong> — Pick words to build a sentence, then say it aloud!
      </div>

      {rules.map((rule, i) => (
        <RuleCard
          key={rule.id}
          rule={rule}
          isOpen={openIdx === i}
          onToggle={() => setOpenIdx(openIdx === i ? null : i)}
        />
      ))}

      {rules.length === 0 && (
        <div style={{ textAlign: 'center', color: 'rgba(255,255,255,0.5)', padding: 20 }}>
          No grammar rules found.
        </div>
      )}
    </div>
  )
}
