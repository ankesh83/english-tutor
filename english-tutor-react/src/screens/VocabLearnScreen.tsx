import React, { useState } from 'react'
import HearButton from '../components/HearButton'
import MicButton from '../components/MicButton'
import ScoreCard from '../components/ScoreCard'
import { AssessResult } from '../api/client'

export interface VocabWord {
  id: string
  word: string
  image: string
  category: string
  age_min: number
  age_max: number
  difficulty: number
  definition: string
  definition_simple: string
  example_sentences: string[]
  fill_in_the_blank: string
  use_it_now: string
  related_words: string[]
  opposite: string | null
  word_family: Record<string, string>
  context_story: string
  memory_tip: string
  hindi_bridge: string
}

interface Props {
  item: VocabWord
  onNext?: () => void
  onRetry?: () => void
}

type Phase = 1 | 2 | 3

const card: React.CSSProperties = {
  background: 'rgba(0,0,0,0.25)',
  borderRadius: 20,
  padding: '20px 24px',
  marginBottom: 16,
}

const sectionLabel: React.CSSProperties = {
  color: 'rgba(255,255,255,0.55)',
  fontSize: '0.8rem',
  fontWeight: 700,
  letterSpacing: 1,
  textTransform: 'uppercase',
  marginBottom: 8,
}

export default function VocabLearnScreen({ item, onNext, onRetry }: Props) {
  const [phase, setPhase] = useState<Phase>(1)
  const [score, setScore] = useState<AssessResult | null>(null)

  const goPhase = (p: Phase) => {
    setPhase(p)
    setScore(null)
  }

  // ── Step indicator ────────────────────────────────────────────────────────
  const StepIndicator = () => (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 0, marginBottom: 20 }}>
      {([1, 2, 3] as Phase[]).map((p, i) => {
        const labels = ['Discover', 'Use it', 'Connect']
        const active = phase === p
        const done = phase > p
        return (
          <React.Fragment key={p}>
            <div
              onClick={() => goPhase(p)}
              style={{
                cursor: 'pointer',
                display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4,
              }}
            >
              <div style={{
                width: 32, height: 32, borderRadius: '50%', display: 'flex',
                alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: '0.9rem',
                background: active ? 'rgba(102,126,234,0.8)' : done ? 'rgba(76,175,80,0.6)' : 'rgba(255,255,255,0.15)',
                border: active ? '2px solid white' : '2px solid transparent',
                color: 'white',
              }}>
                {done ? '✓' : p}
              </div>
              <div style={{
                fontSize: '0.7rem', color: active ? 'white' : 'rgba(255,255,255,0.5)',
                fontWeight: active ? 700 : 400,
              }}>
                {labels[i]}
              </div>
            </div>
            {i < 2 && (
              <div style={{
                height: 2, width: 40, margin: '0 4px', marginBottom: 20,
                background: done ? 'rgba(76,175,80,0.6)' : 'rgba(255,255,255,0.15)',
              }} />
            )}
          </React.Fragment>
        )
      })}
    </div>
  )

  // ── Phase 1: Discover ─────────────────────────────────────────────────────
  const Phase1 = () => (
    <div>
      {/* Word header */}
      <div style={{ ...card, textAlign: 'center' }}>
        <div style={{ fontSize: '3rem', fontWeight: 900, lineHeight: 1, marginBottom: 4 }}>
          {item.word}
        </div>
        <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.8rem', letterSpacing: 1 }}>
          Age {item.age_min}–{item.age_max} &nbsp;·&nbsp; {item.category}
        </div>
      </div>

      {/* Definition */}
      <div style={card}>
        <div style={sectionLabel}>What does it mean?</div>
        <div style={{ color: 'white', fontSize: '1rem', lineHeight: 1.6, marginBottom: 8 }}>
          "{item.definition}"
        </div>
        {item.definition_simple && (
          <div style={{ color: 'rgba(255,255,255,0.65)', fontSize: '0.9rem', fontStyle: 'italic' }}>
            Simply: {item.definition_simple}
          </div>
        )}
      </div>

      {/* Examples */}
      {item.example_sentences && item.example_sentences.length > 0 && (
        <div style={card}>
          <div style={sectionLabel}>Examples</div>
          {item.example_sentences.map((ex, i) => (
            <div key={i} style={{
              color: 'rgba(255,255,255,0.85)', fontSize: '0.95rem',
              paddingLeft: 12, borderLeft: '3px solid rgba(102,126,234,0.6)',
              marginBottom: i < item.example_sentences.length - 1 ? 10 : 0,
              lineHeight: 1.5,
            }}>
              {ex}
            </div>
          ))}
        </div>
      )}

      {/* Memory tip */}
      {item.memory_tip && (
        <div style={{
          ...card,
          background: 'rgba(255,200,0,0.1)',
          border: '1px solid rgba(255,200,0,0.25)',
        }}>
          <div style={{ color: '#FFD700', fontWeight: 700, marginBottom: 6 }}>💡 Memory Tip</div>
          <div style={{ color: 'rgba(255,255,255,0.85)', fontSize: '0.9rem', lineHeight: 1.5 }}>
            {item.memory_tip}
          </div>
        </div>
      )}

      {/* Context story */}
      {item.context_story && (
        <div style={{ ...card, background: 'rgba(86,204,242,0.08)', border: '1px solid rgba(86,204,242,0.2)' }}>
          <div style={{ color: '#56CCF2', fontWeight: 700, marginBottom: 6 }}>📖 Story</div>
          <div style={{ color: 'rgba(255,255,255,0.8)', fontSize: '0.9rem', lineHeight: 1.6 }}>
            {item.context_story}
          </div>
        </div>
      )}

      {/* Actions */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
        <div style={{ flex: 1 }}>
          <HearButton text={item.word} mode="slow" label={`Hear "${item.word}"`} />
        </div>
      </div>
      <button
        onClick={() => goPhase(2)}
        style={{
          width: '100%', padding: '13px 0', borderRadius: 14, border: 'none',
          background: 'linear-gradient(135deg,#667eea,#764ba2)', color: 'white',
          fontSize: '1rem', fontWeight: 700, cursor: 'pointer',
        }}
      >
        Next: Use it →
      </button>
    </div>
  )

  // ── Phase 2: Use it ───────────────────────────────────────────────────────
  const Phase2 = () => (
    <div>
      <div style={card}>
        <div style={sectionLabel}>Now use the word!</div>

        {/* Fill in the blank */}
        {item.fill_in_the_blank && (
          <div style={{ marginBottom: 20 }}>
            <div style={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.9rem', marginBottom: 8 }}>
              Fill in the blank:
            </div>
            <div style={{
              background: 'rgba(255,255,255,0.08)', borderRadius: 12,
              padding: '14px 16px', fontSize: '1.05rem', color: 'white',
              fontStyle: 'italic', lineHeight: 1.6,
            }}>
              "{item.fill_in_the_blank}"
            </div>
          </div>
        )}

        {/* Mic */}
        {!score ? (
          <MicButton targetText={item.word} level={3} onScore={setScore} />
        ) : (
          <ScoreCard
            result={score}
            onRetry={() => setScore(null)}
            onNext={() => goPhase(3)}
          />
        )}

        {/* Use it now prompt */}
        {item.use_it_now && !score && (
          <div style={{
            marginTop: 16, background: 'rgba(86,204,242,0.1)',
            border: '1px solid rgba(86,204,242,0.2)', borderRadius: 12,
            padding: '12px 16px',
          }}>
            <div style={{ color: '#56CCF2', fontWeight: 700, marginBottom: 4, fontSize: '0.85rem' }}>
              💬 Try saying:
            </div>
            <div style={{ color: 'rgba(255,255,255,0.85)', fontSize: '0.95rem', fontStyle: 'italic' }}>
              "{item.use_it_now}"
            </div>
          </div>
        )}
      </div>

      {/* Nav */}
      <div style={{ display: 'flex', gap: 10 }}>
        <button
          onClick={() => goPhase(1)}
          style={{
            flex: 1, padding: '12px 0', borderRadius: 12,
            border: '1.5px solid rgba(255,255,255,0.3)', background: 'transparent',
            color: 'white', cursor: 'pointer', fontWeight: 600,
          }}
        >
          ← Back
        </button>
        {!score && (
          <button
            onClick={() => goPhase(3)}
            style={{
              flex: 1, padding: '12px 0', borderRadius: 12,
              border: '1.5px solid rgba(102,126,234,0.5)',
              background: 'rgba(102,126,234,0.2)',
              color: 'white', cursor: 'pointer', fontWeight: 600,
            }}
          >
            Skip → Connect
          </button>
        )}
      </div>
    </div>
  )

  // ── Phase 3: Connect ──────────────────────────────────────────────────────
  const Phase3 = () => (
    <div>
      <div style={card}>
        <div style={sectionLabel}>Word connections</div>

        {/* Related words */}
        {item.related_words && item.related_words.length > 0 && (
          <div style={{ marginBottom: 20 }}>
            <div style={{ color: 'rgba(255,255,255,0.65)', fontSize: '0.85rem', marginBottom: 10 }}>
              Related words:
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {item.related_words.map((w, i) => (
                <span key={i} style={{
                  background: 'rgba(102,126,234,0.25)', border: '1px solid rgba(102,126,234,0.4)',
                  borderRadius: 20, padding: '5px 14px', color: 'white', fontSize: '0.9rem',
                }}>
                  {w}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Opposite */}
        <div style={{ marginBottom: 20 }}>
          <div style={{ color: 'rgba(255,255,255,0.65)', fontSize: '0.85rem', marginBottom: 8 }}>
            Opposite:
          </div>
          {item.opposite ? (
            <span style={{
              background: 'rgba(244,67,54,0.2)', border: '1px solid rgba(244,67,54,0.35)',
              borderRadius: 20, padding: '5px 14px', color: 'white', fontSize: '0.9rem',
            }}>
              {item.opposite}
            </span>
          ) : (
            <span style={{ color: 'rgba(255,255,255,0.4)', fontSize: '0.85rem', fontStyle: 'italic' }}>
              (none)
            </span>
          )}
        </div>

        {/* Word family */}
        {item.word_family && Object.keys(item.word_family).length > 0 ? (
          <div style={{ marginBottom: 20 }}>
            <div style={{ color: 'rgba(255,255,255,0.65)', fontSize: '0.85rem', marginBottom: 10 }}>
              Word family:
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {Object.entries(item.word_family).map(([form, example], i) => (
                <div key={i} style={{
                  background: 'rgba(255,255,255,0.06)', borderRadius: 10,
                  padding: '8px 14px', fontSize: '0.9rem',
                }}>
                  <span style={{ color: '#56CCF2', fontWeight: 700 }}>{form}:</span>{' '}
                  <span style={{ color: 'rgba(255,255,255,0.8)' }}>{example}</span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div style={{ color: 'rgba(255,255,255,0.4)', fontSize: '0.85rem', marginBottom: 20, fontStyle: 'italic' }}>
            No other word forms
          </div>
        )}

        {/* Hindi bridge */}
        {item.hindi_bridge && (
          <div style={{
            background: 'rgba(255,152,0,0.1)', border: '1px solid rgba(255,152,0,0.25)',
            borderRadius: 14, padding: '14px 16px',
          }}>
            <div style={{ color: '#FF9800', fontWeight: 700, marginBottom: 6 }}>🇮🇳 Hindi Bridge</div>
            <div style={{ color: 'rgba(255,255,255,0.85)', fontSize: '0.9rem', lineHeight: 1.6 }}>
              {item.hindi_bridge}
            </div>
          </div>
        )}
      </div>

      {/* Final actions */}
      <div style={{ display: 'flex', gap: 10 }}>
        <button
          onClick={() => goPhase(2)}
          style={{
            flex: 1, padding: '12px 0', borderRadius: 12,
            border: '1.5px solid rgba(255,255,255,0.3)', background: 'transparent',
            color: 'white', cursor: 'pointer', fontWeight: 600,
          }}
        >
          ← Back
        </button>
        {onNext && (
          <button
            onClick={onNext}
            style={{
              flex: 2, padding: '12px 0', borderRadius: 12, border: 'none',
              background: 'linear-gradient(135deg,#4CAF50,#2e7d32)',
              color: 'white', cursor: 'pointer', fontWeight: 700, fontSize: '1rem',
            }}
          >
            Got it! Next word →
          </button>
        )}
        {onRetry && !onNext && (
          <button
            onClick={onRetry}
            style={{
              flex: 2, padding: '12px 0', borderRadius: 12, border: 'none',
              background: 'linear-gradient(135deg,#667eea,#764ba2)',
              color: 'white', cursor: 'pointer', fontWeight: 700, fontSize: '1rem',
            }}
          >
            Try Again
          </button>
        )}
      </div>
    </div>
  )

  return (
    <div style={{ maxWidth: 600, margin: '0 auto', padding: '0 16px 40px' }}>
      <StepIndicator />
      {phase === 1 && <Phase1 />}
      {phase === 2 && <Phase2 />}
      {phase === 3 && <Phase3 />}
    </div>
  )
}
