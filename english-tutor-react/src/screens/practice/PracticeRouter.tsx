import React from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import Level1Alphabets from './Level1Alphabets'
import Level2Words from './Level2Words'
import Level3Vocab from './Level3Vocab'
import Level4Sentences from './Level4Sentences'
import Level5Stories from './Level5Stories'
import Level6Grammar from './Level6Grammar'
import Level7Paragraphs from './Level7Paragraphs'
import Level8Conversation from './Level8Conversation'

const COMPONENTS: Record<number, React.ComponentType> = {
  1: Level1Alphabets,
  2: Level2Words,
  3: Level3Vocab,
  4: Level4Sentences,
  5: Level5Stories,
  6: Level6Grammar,
  7: Level7Paragraphs,
  8: Level8Conversation,
}

export default function PracticeRouter() {
  const { level } = useParams()
  const navigate = useNavigate()
  const lvl = Number(level) || 1
  const Component = COMPONENTS[lvl]
  if (!Component) {
    return (
      <div style={{ padding: 40, textAlign: 'center' }}>
        <p>Level {lvl} not found.</p>
        <button
          onClick={() => navigate('/dashboard')}
          style={{ marginTop: 16, padding: '10px 20px', borderRadius: 10, border: 'none', background: 'rgba(255,255,255,0.2)', color: 'white', cursor: 'pointer' }}
        >
          ⬅ Dashboard
        </button>
      </div>
    )
  }
  return <Component />
}
