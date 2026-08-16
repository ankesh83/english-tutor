import React, { useState } from 'react'
import { getTTSAudio } from '../api/client'

interface HearButtonProps {
  text: string
  mode?: 'normal' | 'slow' | 'syllable'
  label?: string
  style?: React.CSSProperties
}

export default function HearButton({ text, mode = 'normal', label, style }: HearButtonProps) {
  const [isLoading, setIsLoading] = useState(false)

  const handleClick = async () => {
    if (isLoading) return
    setIsLoading(true)
    try {
      const blob = await getTTSAudio(text, mode)
      if (blob) {
        const url = URL.createObjectURL(blob)
        const audio = new Audio(url)
        audio.onended = () => URL.revokeObjectURL(url)
        await audio.play()
      }
    } catch (err) {
      console.error('TTS error:', err)
    } finally {
      setIsLoading(false)
    }
  }

  const buttonStyle: React.CSSProperties = {
    background: 'transparent',
    border: '2px solid rgba(255,255,255,0.7)',
    borderRadius: 12,
    color: 'white',
    padding: '10px 16px',
    cursor: isLoading ? 'wait' : 'pointer',
    fontSize: '0.95rem',
    width: '100%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    opacity: isLoading ? 0.7 : 1,
    transition: 'opacity 0.2s, border-color 0.2s',
    ...style,
  }

  return (
    <button style={buttonStyle} onClick={handleClick} disabled={isLoading}>
      {isLoading ? (
        <>
          <span
            style={{
              display: 'inline-block',
              width: 16,
              height: 16,
              border: '2px solid rgba(255,255,255,0.4)',
              borderTopColor: 'white',
              borderRadius: '50%',
              animation: 'spin 0.7s linear infinite',
            }}
          />
          Loading…
        </>
      ) : (
        <>
          <span>🔊</span>
          <span>{label ?? text}</span>
        </>
      )}
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </button>
  )
}
