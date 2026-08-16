import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthContext } from '../context/AuthContext'
import { getProgress, getStats, getRecentResults, LevelProgress, UserStats, PracticeResult } from '../api/client'
import { LEVEL_META } from '../constants/api'

const AVATAR_EMOJI: Record<string, string> = {
  bear: '🐻', fox: '🦊', panda: '🐼', lion: '🦁', frog: '🐸', butterfly: '🦋',
}

export default function DashboardScreen() {
  const { user, token, logout } = useAuthContext()
  const navigate = useNavigate()
  const [progress, setProgress] = useState<LevelProgress[]>([])
  const [stats, setStats] = useState<UserStats | null>(null)
  const [recent, setRecent] = useState<PracticeResult[]>([])

  useEffect(() => {
    if (!user || user.user_id === 0) return // demo mode
    const t = token ?? ''
    const uid = user.user_id
    getProgress(uid, t).then(setProgress)
    getStats(uid, t).then(s => { if (s) setStats(s) })
    getRecentResults(uid, t, 5).then(setRecent)
  }, [user, token])

  const progressMap = Object.fromEntries(progress.map(p => [p.level, p]))
  const totalXP = stats?.total_xp ?? user?.xp ?? 0
  const streak = stats?.streak_days ?? 0
  const avatarEmoji = AVATAR_EMOJI[user?.avatar ?? 'bear'] ?? '🌟'

  const cardStyle: React.CSSProperties = {
    background: 'rgba(0,0,0,0.25)', borderRadius: 16, padding: '16px 20px', marginBottom: 12,
  }

  return (
    <div style={{ minHeight: '100vh', maxWidth: 800, margin: '0 auto', padding: '0 16px 40px' }}>
      {/* NavBar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0', borderBottom: '1px solid rgba(255,255,255,0.15)', marginBottom: 24 }}>
        <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>🌟 English Tutor</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize:'0.9rem' }}>{avatarEmoji} {user?.display_name}</span>
          <button onClick={() => navigate('/vocabulary')}
            style={{ padding:'6px 12px', borderRadius:8, border:'1px solid rgba(255,255,255,0.3)', background:'rgba(255,255,255,0.1)', color:'white', cursor:'pointer', fontSize:'0.8rem', fontWeight:600 }}>
            📚 Vocab
          </button>
          <button onClick={() => { logout(); navigate('/login') }}
            style={{ padding: '6px 12px', borderRadius: 8, border: '1px solid rgba(255,255,255,0.3)', background: 'transparent', color: 'white', cursor: 'pointer', fontSize: '0.8rem' }}>
            Logout
          </button>
        </div>
      </div>

      {/* Header */}
      <h2 style={{ fontSize: '1.8rem', fontWeight: 800, marginBottom: 20 }}>Hello, {user?.display_name}! 👋</h2>

      {/* Stats row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 24 }}>
        <div style={{ ...cardStyle, textAlign: 'center' }}>
          <div style={{ fontSize: '2.5rem', fontWeight: 900, color: '#FFD700' }}>{totalXP}</div>
          <div style={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.9rem', marginTop: 4 }}>⭐ Total XP</div>
        </div>
        <div style={{ ...cardStyle, textAlign: 'center' }}>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#FF9800' }}>🔥 {streak} day{streak !== 1 ? 's' : ''}</div>
          <div style={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.9rem', marginTop: 4 }}>Streak</div>
        </div>
      </div>

      {/* Level map */}
      <h3 style={{ marginBottom: 16 }}>🗺️ Your Learning Journey</h3>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px,1fr))', gap: 12, marginBottom: 32 }}>
        {LEVEL_META.map(({ level, name, icon, subtitle }) => {
          const p = progressMap[level]
          const score = p?.best_score ?? 0
          const completed = score >= 80
          return (
            <div key={level} style={{ ...cardStyle, display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ fontSize: '2rem', minWidth: 44, textAlign: 'center' }}>
                {completed ? '✅' : icon}
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>{name}</div>
                <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.78rem', marginTop: 2 }}>{(subtitle as string) ?? ''}</div>
                {score > 0 && (
                  <div style={{ color: score >= 80 ? '#4CAF50' : score >= 60 ? '#FF9800' : '#56CCF2', fontSize: '0.85rem', fontWeight: 700, marginTop: 2 }}>
                    Best: {score.toFixed(0)}%
                  </div>
                )}
              </div>
              <button
                onClick={() => navigate(`/practice/${level}`)}
                style={{ padding: '8px 14px', borderRadius: 10, border: 'none', background: 'linear-gradient(135deg,#667eea,#764ba2)', color: 'white', fontWeight: 700, cursor: 'pointer', fontSize: '0.85rem', whiteSpace: 'nowrap' }}
              >
                ▶ Start
              </button>
            </div>
          )
        })}
      </div>

      {/* Recent practice */}
      <h3 style={{ marginBottom: 12 }}>📊 Recent Practice</h3>
      {recent.length > 0 ? (
        recent.map(r => (
          <div key={r.id} style={{ ...cardStyle, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontWeight: 600 }}>{r.target_text}</span>
            <span style={{ color: r.phoneme_score >= 80 ? '#4CAF50' : r.phoneme_score >= 60 ? '#FF9800' : '#F44336', fontWeight: 700 }}>
              {r.phoneme_score.toFixed(0)}%
            </span>
          </div>
        ))
      ) : (
        <div style={{ ...cardStyle, textAlign: 'center', padding: 32 }}>
          <div style={{ fontSize: '3rem' }}>🎤</div>
          <p>No practice yet! Start Level 1 to begin your journey.</p>
        </div>
      )}
    </div>
  )
}
