import React, { useState, useRef } from 'react'
import { useAuthContext } from '../context/AuthContext'
import { useAudio } from '../hooks/useAudio'
import { assessPronunciation, AssessResult } from '../api/client'

interface Props {
  targetText: string
  level: number
  onScore: (result: AssessResult, audioBlob?: Blob) => void
}

type Stage = 'idle' | 'recording' | 'review' | 'scoring'

export default function MicButton({ targetText, level, onScore }: Props) {
  const { user, token } = useAuthContext()
  const { startRecording, stopRecording, isRecording, error: audioError } = useAudio()
  const [stage, setStage] = useState<Stage>('idle')
  const [error, setError] = useState('')
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const blobRef  = useRef<Blob | null>(null)
  const urlRef   = useRef<string | null>(null)

  // ── Step 1: Start recording ───────────────────────────────────────────────
  const handleStartRecording = async () => {
    setError('')
    await startRecording()
    setStage('recording')
  }

  // ── Step 2: Stop recording → play back ────────────────────────────────────
  const handleStopRecording = async () => {
    const blob = await stopRecording()
    if (!blob) { setError('No audio captured. Try again.'); setStage('idle'); return }

    blobRef.current = blob

    // Revoke previous URL if any
    if (urlRef.current) URL.revokeObjectURL(urlRef.current)
    const url = URL.createObjectURL(blob)
    urlRef.current = url

    // Auto-play so user hears themselves immediately
    const audio = new Audio(url)
    audioRef.current = audio
    audio.play().catch(() => {/* autoplay blocked — user can click play */})

    setStage('review')
  }

  // ── Step 3: Send to backend for evaluation ────────────────────────────────
  const handleEvaluate = async () => {
    if (!blobRef.current) return
    setStage('scoring')
    const result = await assessPronunciation(
      blobRef.current, targetText, level,
      user?.user_id ?? null,
      token ?? null,
    )
    const capturedBlob = blobRef.current  // capture before clearing
    setStage('idle')
    blobRef.current = null
    if (urlRef.current) { URL.revokeObjectURL(urlRef.current); urlRef.current = null }
    if (result) onScore(result, capturedBlob ?? undefined)
    else setError('⚠️ Scoring failed. Check the backend is running and try again.')
  }

  // ── Re-record ─────────────────────────────────────────────────────────────
  const handleReRecord = () => {
    if (urlRef.current) { URL.revokeObjectURL(urlRef.current); urlRef.current = null }
    blobRef.current = null
    setStage('idle')
    setError('')
  }

  const btn = (label: string, onClick: () => void, bg: string, disabled = false): React.ReactNode => (
    <button onClick={onClick} disabled={disabled} style={{
      width: '100%', padding: '14px 0', borderRadius: 14, border: 'none',
      background: bg, color: 'white', fontSize: '1rem', fontWeight: 700,
      cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.7 : 1,
      transition: 'all 0.2s',
    }}>{label}</button>
  )

  return (
    <div>
      <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.6} }`}</style>

      {(error || audioError) && (
        <div style={{ background:'rgba(244,67,54,0.2)', borderRadius:8, padding:'8px 12px',
                      marginBottom:10, fontSize:'0.85rem', color:'#ffcdd2' }}>
          {error || audioError}
        </div>
      )}

      {/* ── IDLE: tap to start ── */}
      {stage === 'idle' && btn('🎤 Tap to Speak', handleStartRecording, 'linear-gradient(135deg,#4CAF50,#2e7d32)')}

      {/* ── RECORDING: tap to stop ── */}
      {stage === 'recording' && (
        <div>
          <button onClick={handleStopRecording} style={{
            width:'100%', padding:'14px 0', borderRadius:14, border:'none',
            background:'linear-gradient(135deg,#F44336,#b71c1c)', color:'white',
            fontSize:'1rem', fontWeight:700, cursor:'pointer',
            animation:'pulse 1.5s infinite',
          }}>⏹ Tap to Stop</button>
          <div style={{ textAlign:'center', marginTop:8, color:'rgba(255,255,255,0.7)', fontSize:'0.85rem' }}>
            🔴 Recording… tap again to stop
          </div>
        </div>
      )}

      {/* ── REVIEW: hear yourself + decide ── */}
      {stage === 'review' && (
        <div style={{ display:'flex', flexDirection:'column', gap:10 }}>
          <div style={{ background:'rgba(255,255,255,0.1)', borderRadius:12,
                        padding:'12px 16px', textAlign:'center', fontSize:'0.9rem',
                        color:'rgba(255,255,255,0.8)' }}>
            🎧 Listen to your recording:
          </div>

          {/* Native audio player for playback */}
          {urlRef.current && (
            <audio controls src={urlRef.current} style={{ width:'100%', borderRadius:10 }} />
          )}

          <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:10 }}>
            {btn('🔄 Re-record', handleReRecord, 'rgba(255,255,255,0.15)')}
            {btn('📊 Check My Pronunciation', handleEvaluate, 'linear-gradient(135deg,#667eea,#764ba2)')}
          </div>
        </div>
      )}

      {/* ── SCORING: spinner ── */}
      {stage === 'scoring' && (
        <div style={{ textAlign:'center', padding:'20px 0', color:'rgba(255,255,255,0.8)' }}>
          <div style={{ fontSize:'1.8rem', marginBottom:8 }}>⏳</div>
          Tara is listening…
        </div>
      )}
    </div>
  )
}
