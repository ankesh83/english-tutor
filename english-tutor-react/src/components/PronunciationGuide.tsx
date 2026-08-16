import React from 'react'

interface Props { item: Record<string, any> }

export default function PronunciationGuide({ item }: Props) {
  const sayItLike     = item.say_it_like ?? item.sound_like ?? ''
  const syllables     = item.syllables ?? []
  const stressSyl     = item.stress_syllable ?? 1
  const firstHindi    = item.first_sound_hindi ?? ''
  const mouthTip      = item.mouth_tip ?? item.hindi_hint ?? ''
  const commonMistake = item.common_mistake ?? ''

  const boxStyle: React.CSSProperties = {
    background: 'rgba(0,0,0,0.25)', borderRadius: 16, padding: '16px 20px', marginBottom: 10,
  }
  const labelStyle: React.CSSProperties = {
    color: 'rgba(255,255,255,0.5)', fontSize: '0.75rem', textTransform: 'uppercase',
    letterSpacing: 1, marginBottom: 10,
  }

  return (
    <div>
      <div style={boxStyle}>
        <div style={labelStyle}>🗣️ How to say it</div>
        {sayItLike && (
          <div style={{ fontSize: '1.2rem', fontWeight: 700, marginBottom: 8 }}>
            Say it like: <span style={{ color: '#56CCF2' }}>"{sayItLike}"</span>
          </div>
        )}
        {syllables.length > 0 && (
          <div style={{ marginBottom: 8, fontSize: '1rem' }}>
            Syllables:{' '}
            {syllables.map((syl: string, i: number) => (
              <span key={i}>
                {i > 0 && <span style={{ color: 'rgba(255,255,255,0.4)', margin: '0 4px' }}>·</span>}
                <span style={{
                  fontWeight: i + 1 === stressSyl ? 900 : 400,
                  color: i + 1 === stressSyl ? '#FFD700' : 'rgba(255,255,255,0.85)',
                  fontSize: i + 1 === stressSyl ? '1.15rem' : '1rem',
                }}>
                  {i + 1 === stressSyl ? syl.toUpperCase() : syl}
                </span>
              </span>
            ))}
          </div>
        )}
        {firstHindi && (
          <div style={{ color: 'rgba(255,255,255,0.8)', fontSize: '0.95rem' }}>
            🔤 First sound like Hindi: <strong style={{ fontSize: '1.2rem', color: '#FFD700' }}>{firstHindi}</strong>
          </div>
        )}
      </div>
      {mouthTip && (
        <div style={{ background: 'rgba(102,126,234,0.2)', borderRadius: 12, padding: '10px 14px', marginBottom: 8, fontSize: '0.9rem' }}>
          👄 <strong>Tip:</strong> {mouthTip}
        </div>
      )}
      {commonMistake && (
        <div style={{ background: 'rgba(244,67,54,0.15)', borderLeft: '3px solid #F44336', borderRadius: 8, padding: '10px 14px', marginBottom: 8, fontSize: '0.9rem' }}>
          ⚠️ {commonMistake}
        </div>
      )}
    </div>
  )
}
