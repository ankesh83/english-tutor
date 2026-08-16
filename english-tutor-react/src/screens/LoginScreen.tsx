import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthContext } from '../context/AuthContext'
import { login, register } from '../api/client'
import { AVATARS } from '../constants/api'

export default function LoginScreen() {
  const { setAuth, setDemoMode } = useAuthContext()
  const navigate = useNavigate()
  const [tab, setTab] = useState<'login' | 'register'>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [avatar, setAvatar] = useState('bear')
  const [age, setAge] = useState<number>(8)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleLogin = async () => {
    if (!username || !password) { setError('Please enter username and password.'); return }
    setLoading(true); setError('')
    const { result, error: err } = await login(username, password)
    setLoading(false)
    if (result) { setAuth(result); navigate('/dashboard') }
    else setError(err)
  }

  const handleRegister = async () => {
    if (!displayName || !username || !password) { setError('Please fill in all fields.'); return }
    if (password.length < 4) { setError('Password must be at least 4 characters.'); return }
    setLoading(true); setError('')
    const { result, error: err } = await register(username, displayName, password, avatar, 'hi', age)
    setLoading(false)
    if (result) { setAuth(result); navigate('/dashboard') }
    else setError(err)
  }

  const cardStyle: React.CSSProperties = {
    background: 'rgba(0,0,0,0.3)', borderRadius: 20, padding: '32px 28px',
    maxWidth: 420, margin: '0 auto', backdropFilter: 'blur(10px)',
  }
  const inputStyle: React.CSSProperties = {
    width: '100%', padding: '10px 14px', borderRadius: 10, border: '1.5px solid rgba(255,255,255,0.3)',
    background: 'rgba(255,255,255,0.1)', color: 'white', fontSize: '1rem',
    outline: 'none', marginBottom: 12, boxSizing: 'border-box',
  }
  const btnStyle: React.CSSProperties = {
    width: '100%', padding: '12px 0', borderRadius: 12, border: 'none',
    background: 'linear-gradient(135deg,#667eea,#764ba2)', color: 'white',
    fontSize: '1rem', fontWeight: 700, cursor: loading ? 'not-allowed' : 'pointer',
    opacity: loading ? 0.7 : 1, marginTop: 8,
  }
  const tabStyle = (active: boolean): React.CSSProperties => ({
    flex: 1, padding: '10px 0', border: 'none', cursor: 'pointer', fontWeight: 600,
    fontSize: '0.95rem',
    background: active ? 'rgba(255,255,255,0.2)' : 'transparent',
    color: active ? 'white' : 'rgba(255,255,255,0.6)',
    borderRadius: active ? '10px 10px 0 0' : 0,
  })

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: 20 }}>
      <div style={{ textAlign: 'center', marginBottom: 32 }}>
        <div style={{ fontSize: '5rem' }}>🌟</div>
        <h1 style={{ fontSize: '2.2rem', fontWeight: 800, margin: '8px 0 4px' }}>English Tutor</h1>
        <p style={{ color: 'rgba(255,255,255,0.8)', fontSize: '1rem' }}>Learn English — one word at a time!</p>
        <p style={{ fontSize: '1.3rem', marginTop: 4 }}>नमस्ते! 🙏</p>
      </div>
      <div style={cardStyle}>
        {/* Tab buttons */}
        <div style={{ display: 'flex', marginBottom: 20 }}>
          <button style={tabStyle(tab === 'login')} onClick={() => { setTab('login'); setError('') }}>🔐 Login</button>
          <button style={tabStyle(tab === 'register')} onClick={() => { setTab('register'); setError('') }}>✨ New Learner</button>
        </div>

        {error && (
          <div style={{ background: 'rgba(244,67,54,0.2)', borderRadius: 8, padding: '8px 12px', marginBottom: 12, color: '#ffcdd2', fontSize: '0.9rem' }}>
            {error}
          </div>
        )}

        {tab === 'login' ? (
          <>
            <input style={inputStyle} placeholder="👤 Username" value={username} onChange={e => setUsername(e.target.value)} />
            <input style={inputStyle} placeholder="🔑 Password" type="password" value={password} onChange={e => setPassword(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleLogin()} />
            <button style={btnStyle} onClick={handleLogin} disabled={loading}>{loading ? '...' : '🚀 Let\'s Go!'}</button>
          </>
        ) : (
          <>
            <input style={inputStyle} placeholder="😊 Your Name (Arjun / Priya)" value={displayName} onChange={e => setDisplayName(e.target.value)} />
            <input style={inputStyle} placeholder="👤 Choose Username" value={username} onChange={e => setUsername(e.target.value)} />
            <input style={inputStyle} placeholder="🔑 Choose Password" type="password" value={password} onChange={e => setPassword(e.target.value)} />
            <p style={{ color: 'rgba(255,255,255,0.7)', marginBottom: 8, fontSize: '0.9rem' }}>🐾 Pick your avatar:</p>
            <div style={{ display: 'flex', gap: 8, marginBottom: 16, flexWrap: 'wrap' }}>
              {AVATARS.map(a => (
                <div
                  key={a.slug}
                  onClick={() => setAvatar(a.slug)}
                  style={{
                    fontSize: '2rem', cursor: 'pointer', padding: '8px', borderRadius: 12,
                    background: avatar === a.slug ? 'rgba(255,255,255,0.3)' : 'rgba(255,255,255,0.1)',
                    border: avatar === a.slug ? '2px solid white' : '2px solid transparent',
                    transition: 'all 0.2s',
                  }}
                >
                  {a.emoji}
                </div>
              ))}
            </div>
            <p style={{ color:'rgba(255,255,255,0.7)', marginBottom:6, fontSize:'0.9rem' }}>
              🎂 How old are you?
            </p>
            <div style={{ display:'flex', gap:8, flexWrap:'wrap', marginBottom:16 }}>
              {[
                { label:'6-7', value:6, emoji:'🌱' },
                { label:'8-9', value:8, emoji:'🌿' },
                { label:'10-11', value:10, emoji:'🌳' },
                { label:'12-13', value:12, emoji:'🌟' },
                { label:'14+', value:14, emoji:'🚀' },
              ].map(opt => (
                <div key={opt.value} onClick={() => setAge(opt.value)} style={{
                  cursor:'pointer', padding:'8px 14px', borderRadius:12, fontSize:'0.9rem',
                  background: age === opt.value ? 'rgba(255,255,255,0.3)' : 'rgba(255,255,255,0.1)',
                  border: age === opt.value ? '2px solid white' : '2px solid transparent',
                  color: 'white', fontWeight: age === opt.value ? 700 : 400,
                }}>
                  {opt.emoji} {opt.label}
                </div>
              ))}
            </div>
            <button style={btnStyle} onClick={handleRegister} disabled={loading}>{loading ? '...' : '🌟 Create My Account!'}</button>
          </>
        )}

        <div style={{ textAlign: 'center', marginTop: 16, color: 'rgba(255,255,255,0.5)', fontSize: '0.85rem' }}>— or —</div>
        <button style={{ ...btnStyle, background: 'rgba(255,255,255,0.15)', marginTop: 8 }} onClick={() => { setDemoMode(); navigate('/dashboard') }}>
          🎮 Demo Mode (no account needed)
        </button>
      </div>
    </div>
  )
}
