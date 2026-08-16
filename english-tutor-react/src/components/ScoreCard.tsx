import React, { useState } from 'react'
import { AssessResult } from '../api/client'

interface ScoreCardProps {
  result: AssessResult
  onNext?: () => void
  onRetry?: () => void
}

// IPA → { English display, Hindi sound, tip for improvement }
const IPA_TIPS: Record<string, { char: string; hindi: string; tip: string }> = {
  'æ':  { char:'a',  hindi:'ऐ',  tip:'Open mouth wide like a big smile 😊 — short "ऐ"' },
  'eɪ': { char:'a',  hindi:'ए',  tip:'Say "ay" — like Hindi "ए". Not "aa"!' },
  'ɪ':  { char:'i',  hindi:'इ',  tip:'Short quick "i" — don\'t stretch it' },
  'iː': { char:'ee', hindi:'ई',  tip:'Stretch it long! Like Hindi "ई"' },
  'ʌ':  { char:'u',  hindi:'अ',  tip:'Relaxed "uh" — mouth easy, not tight' },
  'uː': { char:'oo', hindi:'ऊ',  tip:'Round lips like a circle 🔵 — Hindi "ऊ"' },
  'ɒ':  { char:'o',  hindi:'ऑ',  tip:'Drop your jaw wide and say "ऑ"' },
  'oʊ': { char:'o',  hindi:'ओ',  tip:'Say "oh" — Hindi "ओ". Not "aa"!' },
  'aɪ': { char:'i',  hindi:'आई', tip:'Say "aa" then "ee" quickly — "आई"' },
  'aʊ': { char:'ou', hindi:'आउ', tip:'Say "aa" then "oo" quickly' },
  'ð':  { char:'th', hindi:'द',  tip:'Tongue gently between teeth, hum — soft "th" like "the"' },
  'θ':  { char:'th', hindi:'थ',  tip:'Tongue between teeth, blow air — hard "th" like "three"' },
  'v':  { char:'v',  hindi:'व',  tip:'Top teeth on lower lip — not "b"! 🦷' },
  'w':  { char:'w',  hindi:'व',  tip:'Round lips first like blowing a kiss 💋 then say "uh"' },
  'ŋ':  { char:'ng', hindi:'ङ',  tip:'Close back of mouth — like "sing" or "ring" 🎵' },
  'ʃ':  { char:'sh', hindi:'श',  tip:'Tell someone to be quiet — shhhh! 🤫' },
  'dʒ': { char:'j',  hindi:'ज',  tip:'Tongue on roof of mouth then "j" — Hindi "ज"' },
  'tʃ': { char:'ch', hindi:'च',  tip:'Like Hindi "च" — tongue on roof, breathe out' },
  'r':  { char:'r',  hindi:'र',  tip:'Curl tongue back — do NOT roll it like Hindi "र" 🚫' },
  'f':  { char:'f',  hindi:'फ',  tip:'Upper teeth on lower lip, blow air out 💨' },
  'z':  { char:'z',  hindi:'ज़',  tip:'Like a bee buzzing — zzzzz! 🐝 Hindi "ज़"' },
  'l':  { char:'l',  hindi:'ल',  tip:'Touch tongue tip just behind top teeth — Hindi "ल"' },
  'n':  { char:'n',  hindi:'न',  tip:'Touch tongue to roof of mouth and hum — Hindi "न"' },
  'm':  { char:'m',  hindi:'म',  tip:'Close lips completely and hum — Hindi "म"' },
  'p':  { char:'p',  hindi:'प',  tip:'Close lips, build air, pop them open — Hindi "प"' },
  'b':  { char:'b',  hindi:'ब',  tip:'Like "p" but with voice — Hindi "ब"' },
  't':  { char:'t',  hindi:'ट',  tip:'Tap tongue on roof quickly — lighter than Hindi "ट"' },
  'd':  { char:'d',  hindi:'ड',  tip:'Like "t" but with voice — lighter than Hindi "ड"' },
  'k':  { char:'k',  hindi:'क',  tip:'Back of tongue touches back of mouth — Hindi "क"' },
  'g':  { char:'g',  hindi:'ग',  tip:'Like "k" but with voice from throat — Hindi "ग"' },
  's':  { char:'s',  hindi:'स',  tip:'Show teeth slightly and blow — ssss! Hindi "स"' },
  'h':  { char:'h',  hindi:'ह',  tip:'Just breathe out — no extra sound. Hindi "ह"' },
}

function getInfo(ipa: string) {
  return IPA_TIPS[ipa] ?? { char: ipa, hindi: '', tip: `Practice the "${ipa}" sound carefully` }
}

function getScoreColor(score: number): string {
  if (score >= 80) return '#4CAF50'
  if (score >= 60) return '#FF9800'
  return '#F44336'
}

function getStars(score: number): string {
  if (score >= 80) return '⭐⭐⭐'
  if (score >= 60) return '⭐⭐'
  return '⭐'
}

const card: React.CSSProperties = {
  background: 'rgba(0,0,0,0.25)', borderRadius: 16, padding: '14px 18px', marginBottom: 12,
}

export default function ScoreCard({ result, onNext, onRetry }: ScoreCardProps) {
  const [showAll, setShowAll] = useState(false)
  const score     = Math.round(result.phoneme_score)
  const xp        = Math.max(20, Math.round(score * 0.15))
  const phonemes  = result.phoneme_detail ?? []
  const isLong    = phonemes.length > 6  // sentence / story

  // Split into weak vs strong
  const weak   = phonemes.filter(p => p.score < 80).sort((a,b) => a.score - b.score)
  const strong = phonemes.filter(p => p.score >= 80)
  const shownWeak = showAll ? weak : weak.slice(0, 4)

  // Auto-generate summary line for long sentences
  const worstSound = weak.length > 0 ? getInfo(weak[0].phoneme) : null
  const bestSound  = strong.length > 0 ? getInfo(strong[strong.length-1].phoneme) : null

  return (
    <div style={card}>

      {/* ── Score header ─────────────────────────────────────── */}
      <div style={{ textAlign:'center', marginBottom:16 }}>
        <div style={{ fontSize:'4rem', fontWeight:'bold', color:getScoreColor(score), lineHeight:1 }}>
          {score}%
        </div>
        <div style={{ fontSize:'1.8rem', margin:'8px 0' }}>{getStars(score)}</div>
        <div style={{ color:'#FFD700', fontWeight:'bold', fontSize:'1.1rem' }}>+{xp} XP earned!</div>
      </div>

      {/* ── What you said ────────────────────────────────────── */}
      {result.transcribed && (
        <div style={{ ...card, background:'rgba(255,255,255,0.08)' }}>
          <div style={{ color:'rgba(255,255,255,0.55)', fontSize:'0.8rem', marginBottom:4 }}>You said:</div>
          <div style={{ color:'white', fontStyle:'italic' }}>"{result.transcribed}"</div>
        </div>
      )}

      {/* ── Tara's feedback ──────────────────────────────────── */}
      {result.feedback_text && (
        <div style={{ ...card, background:'rgba(86,204,242,0.1)', border:'1px solid rgba(86,204,242,0.25)' }}>
          <div style={{ color:'#56CCF2', fontWeight:'bold', marginBottom:6 }}>🤖 Tara says:</div>
          <div style={{ color:'white', lineHeight:1.55 }}>{result.feedback_text}</div>
        </div>
      )}

      {/* ── Sentence-level summary (long content) ────────────── */}
      {isLong && (phonemes.length > 0) && (
        <div style={{ ...card, background:'rgba(255,255,255,0.06)' }}>
          <div style={{ color:'rgba(255,255,255,0.7)', fontSize:'0.8rem', fontWeight:'bold', marginBottom:10 }}>
            📊 Summary
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr 1fr', gap:8, textAlign:'center' }}>
            <div>
              <div style={{ color:'rgba(255,255,255,0.5)', fontSize:'0.75rem' }}>Sounds scored</div>
              <div style={{ color:'white', fontWeight:'bold', fontSize:'1.2rem' }}>{phonemes.length}</div>
            </div>
            <div>
              <div style={{ color:'rgba(255,255,255,0.5)', fontSize:'0.75rem' }}>✅ Good</div>
              <div style={{ color:'#4CAF50', fontWeight:'bold', fontSize:'1.2rem' }}>{strong.length}</div>
            </div>
            <div>
              <div style={{ color:'rgba(255,255,255,0.5)', fontSize:'0.75rem' }}>🔁 Practise</div>
              <div style={{ color:'#FF9800', fontWeight:'bold', fontSize:'1.2rem' }}>{weak.length}</div>
            </div>
          </div>
          {worstSound && (
            <div style={{ marginTop:10, padding:'8px 12px', background:'rgba(244,67,54,0.12)', borderRadius:10, fontSize:'0.85rem' }}>
              🎯 <strong>Focus on:</strong> the "{worstSound.char}" sound ({Math.round(weak[0].score)}%)
              {worstSound.hindi && <span style={{ color:'rgba(255,255,255,0.6)' }}> — Hindi: {worstSound.hindi}</span>}
            </div>
          )}
          {bestSound && strong.length >= 3 && (
            <div style={{ marginTop:6, padding:'8px 12px', background:'rgba(76,175,80,0.12)', borderRadius:10, fontSize:'0.85rem' }}>
              🌟 <strong>Strongest:</strong> the "{bestSound.char}" sound — great job!
            </div>
          )}
          {result.completeness < 95 && (
            <div style={{ marginTop:6, padding:'8px 12px', background:'rgba(255,152,0,0.12)', borderRadius:10, fontSize:'0.85rem' }}>
              📝 <strong>Completeness:</strong> {Math.round(result.completeness)}%
              {result.completeness < 80 && ' — try saying ALL the words'}
            </div>
          )}
        </div>
      )}

      {/* ── Sound breakdown — all sounds with bar + tip for weak ─── */}
      {phonemes.length > 0 && (
        <div style={{ marginBottom:14 }}>
          <div style={{ color:'rgba(255,255,255,0.7)', fontSize:'0.85rem', fontWeight:'bold', marginBottom:10 }}>
            🔤 Sound breakdown:
          </div>

          {/* All sounds sorted weak→strong */}
          {[...weak, ...strong].slice(0, showAll ? 999 : 8).map((ph, i) => {
            const info  = getInfo(ph.phoneme)
            const pct   = Math.round(ph.score)
            const color = getScoreColor(pct)
            const isWeak = pct < 80
            return (
              <div key={i} style={{
                background: isWeak ? 'rgba(0,0,0,0.25)' : 'rgba(76,175,80,0.06)',
                border: `1px solid ${isWeak ? 'rgba(255,255,255,0.08)' : 'rgba(76,175,80,0.15)'}`,
                borderRadius:12, padding:'10px 14px', marginBottom:8,
              }}>
                <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:5 }}>
                  <div style={{ display:'flex', alignItems:'center', gap:8 }}>
                    <span style={{ fontSize:'1.1rem', fontWeight:'bold', color:'white' }}>"{info.char}"</span>
                    {info.hindi && <span style={{ color:'rgba(255,255,255,0.45)', fontSize:'0.85rem' }}>{info.hindi}</span>}
                  </div>
                  <span style={{ fontWeight:'bold', color, fontSize:'0.95rem' }}>
                    {pct}% {pct >= 90 ? '✅' : pct >= 80 ? '👍' : pct >= 60 ? '⚠️' : '❌'}
                  </span>
                </div>
                <div style={{ background:'rgba(255,255,255,0.1)', borderRadius:4, height:6, marginBottom: isWeak ? 8 : 0 }}>
                  <div style={{ width:`${pct}%`, background:color, borderRadius:4, height:'100%', transition:'width 0.6s ease' }} />
                </div>
                {isWeak && (
                  <div style={{ color:'rgba(255,255,255,0.65)', fontSize:'0.8rem', lineHeight:1.5 }}>
                    💡 {info.tip}
                  </div>
                )}
              </div>
            )
          })}

          {phonemes.length > 8 && !showAll && (
            <button onClick={() => setShowAll(true)} style={{
              background:'transparent', border:'1px solid rgba(255,255,255,0.2)',
              borderRadius:8, color:'rgba(255,255,255,0.6)', cursor:'pointer',
              fontSize:'0.8rem', padding:'6px 12px', width:'100%', marginTop:4,
            }}>
              Show all {phonemes.length} sounds ▾
            </button>
          )}

          {weak.length === 0 && (
            <div style={{ textAlign:'center', padding:'6px 0', color:'rgba(255,255,255,0.55)', fontSize:'0.85rem' }}>
              🎯 All sounds were great — keep it up!
            </div>
          )}
        </div>
      )}

      {/* ── Action buttons ────────────────────────────────────── */}
      <div style={{ display:'flex', gap:10 }}>
        {onRetry && (
          <button onClick={onRetry} style={{
            flex:1, background:'rgba(244,67,54,0.2)', border:'1px solid #F44336',
            borderRadius:12, color:'white', padding:'12px 0', cursor:'pointer',
            fontSize:'1rem', fontWeight:'bold',
          }}>🔄 Try Again</button>
        )}
        {onNext && (
          <button onClick={onNext} style={{
            flex:1, background:'rgba(76,175,80,0.2)', border:'1px solid #4CAF50',
            borderRadius:12, color:'white', padding:'12px 0', cursor:'pointer',
            fontSize:'1rem', fontWeight:'bold',
          }}>Next ➡</button>
        )}
      </div>
    </div>
  )
}
