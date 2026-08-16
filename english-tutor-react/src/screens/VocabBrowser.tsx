/**
 * VocabBrowser — lists all words from vocabulary.json grouped by age band.
 * Clicking a word opens VocabLearnScreen for the 3-phase native-speaker experience.
 */
import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthContext } from '../context/AuthContext'
import VocabLearnScreen from './VocabLearnScreen'

interface VocabWord {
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

const AGE_BANDS = [
  { label: '🌱 Age 6–8',  min: 6,  max: 8  },
  { label: '🌿 Age 8–10', min: 8,  max: 10 },
  { label: '🌳 Age 10–12',min: 10, max: 12 },
  { label: '🚀 Age 12+',  min: 12, max: 99 },
]

const CATEGORY_ICONS: Record<string, string> = {
  food: '🍎', animals: '🐾', family: '👨‍👩‍👧', actions: '🏃',
  nature: '🌿', describing: '✨', emotions: '❤️', academic: '📚',
  world: '🌍', abstract: '💭',
}

export default function VocabBrowser() {
  const { user } = useAuthContext()
  const navigate   = useNavigate()
  const learnerAge = user?.age ?? 8
  const [words, setWords]         = useState<VocabWord[]>([])
  const [selected, setSelected]   = useState<VocabWord | null>(null)
  const [filterAge, setFilterAge] = useState<boolean>(true)
  const [search, setSearch]       = useState('')

  useEffect(() => {
    // vocabulary.json is in /data/ — serve it via a backend endpoint or fetch directly
    fetch('/vocabulary.json')
      .then(r => r.ok ? r.json() : null)
      .catch(() => null)
      .then(data => {
        if (data?.words) {
          setWords(data.words)
        } else {
          // Fallback: fetch from backend as static file isn't served
          // In dev, the data/ folder isn't served by Vite by default
          // So we embed a small starter set
          setWords(STARTER_WORDS)
        }
      })
  }, [])

  if (selected) {
    return (
      <div style={{ minHeight:'100vh', maxWidth:600, margin:'0 auto', padding:'0 16px 40px' }}>
        <div style={{ padding:'16px 0' }}>
          <button onClick={() => setSelected(null)}
            style={{ background:'transparent', border:'none', color:'rgba(255,255,255,0.7)', cursor:'pointer', fontSize:'1rem' }}>
            ⬅ Back to Vocabulary
          </button>
        </div>
        <VocabLearnScreen item={selected} onNext={() => {
          // move to next word in list
          const idx = filtered.indexOf(selected)
          if (idx < filtered.length - 1) setSelected(filtered[idx + 1])
          else setSelected(null)
        }} onRetry={() => setSelected(selected)} />
      </div>
    )
  }

  const filtered = words.filter(w => {
    const ageOk = !filterAge || (w.age_min <= learnerAge && w.age_max >= learnerAge)
    const searchOk = !search || w.word.toLowerCase().includes(search.toLowerCase())
    return ageOk && searchOk
  })

  const card: React.CSSProperties = {
    background: 'rgba(0,0,0,0.25)', borderRadius: 16, padding: '14px 18px', marginBottom: 12,
  }

  return (
    <div style={{ minHeight:'100vh', maxWidth:700, margin:'0 auto', padding:'0 16px 40px' }}>
      {/* Header */}
      <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', padding:'16px 0', marginBottom:8 }}>
        <button onClick={() => navigate('/dashboard')}
          style={{ background:'transparent', border:'none', color:'rgba(255,255,255,0.7)', cursor:'pointer', fontSize:'1rem' }}>
          ⬅ Dashboard
        </button>
        <span style={{ background:'rgba(255,255,255,0.15)', borderRadius:20, padding:'4px 16px', fontSize:'0.85rem', fontWeight:700 }}>
          📚 Vocabulary
        </span>
      </div>

      <h2 style={{ marginBottom:6 }}>📚 Vocabulary Learning</h2>
      <p style={{ color:'rgba(255,255,255,0.6)', fontSize:'0.9rem', marginBottom:20 }}>
        Learn words the way native English speakers do — with meaning, examples, and memory tips.
        {user?.age && <span> Showing words for age {user.age} {filterAge ? '' : '(filter off)'}.</span>}
      </p>

      {/* Controls */}
      <div style={{ display:'flex', gap:10, marginBottom:20, flexWrap:'wrap' }}>
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="🔍 Search words..."
          style={{ flex:1, minWidth:160, padding:'9px 14px', borderRadius:10,
                   border:'1.5px solid rgba(255,255,255,0.2)', background:'rgba(255,255,255,0.1)',
                   color:'white', fontSize:'0.95rem', outline:'none' }}
        />
        <button onClick={() => setFilterAge(f => !f)} style={{
          padding:'9px 16px', borderRadius:10, fontSize:'0.85rem', cursor:'pointer',
          background: filterAge ? 'rgba(102,126,234,0.4)' : 'rgba(255,255,255,0.1)',
          border:`1.5px solid ${filterAge ? '#667eea' : 'rgba(255,255,255,0.2)'}`,
          color:'white', fontWeight:600,
        }}>
          {filterAge ? `🎂 Age ${user?.age ?? 8} filter ON` : '🎂 Age filter OFF'}
        </button>
      </div>

      {/* Word count */}
      <div style={{ color:'rgba(255,255,255,0.5)', fontSize:'0.8rem', marginBottom:12 }}>
        {filtered.length} word{filtered.length !== 1 ? 's' : ''} {search ? `matching "${search}"` : ''}
      </div>

      {/* Word grid */}
      {filtered.length === 0 ? (
        <div style={{ ...card, textAlign:'center', padding:40, color:'rgba(255,255,255,0.5)' }}>
          No words found. Try turning off the age filter or clearing the search.
        </div>
      ) : (
        <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill, minmax(180px,1fr))', gap:10 }}>
          {filtered.map(w => (
            <button key={w.id} onClick={() => setSelected(w)} style={{
              background:'rgba(0,0,0,0.2)', border:'1.5px solid rgba(255,255,255,0.08)',
              borderRadius:14, padding:'14px 12px', cursor:'pointer', textAlign:'left',
              transition:'all 0.15s', color:'white',
            }}
            onMouseEnter={e => (e.currentTarget.style.background = 'rgba(255,255,255,0.12)')}
            onMouseLeave={e => (e.currentTarget.style.background = 'rgba(0,0,0,0.2)')}
            >
              <div style={{ fontSize:'2rem', marginBottom:6 }}>{w.image}</div>
              <div style={{ fontWeight:700, fontSize:'1rem', marginBottom:2 }}>{w.word}</div>
              <div style={{ color:'rgba(255,255,255,0.5)', fontSize:'0.75rem', marginBottom:6 }}>
                {CATEGORY_ICONS[w.category] ?? '📌'} {w.category}
              </div>
              <div style={{ color:'rgba(255,255,255,0.65)', fontSize:'0.78rem', lineHeight:1.4,
                            overflow:'hidden', display:'-webkit-box',
                            WebkitLineClamp:2, WebkitBoxOrient:'vertical' }}>
                {w.definition_simple}
              </div>
              <div style={{ marginTop:8, display:'flex', gap:6, alignItems:'center' }}>
                <span style={{ background:'rgba(255,255,255,0.1)', borderRadius:10,
                               padding:'2px 8px', fontSize:'0.7rem', color:'rgba(255,255,255,0.5)' }}>
                  Age {w.age_min}–{w.age_max}
                </span>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

// Starter words embedded so the screen works without a static file server
const STARTER_WORDS: VocabWord[] = [
  { id:'v001', word:'apple', image:'🍎', category:'food', age_min:6, age_max:10, difficulty:1,
    definition:'A round fruit that can be red, green, or yellow and tastes sweet and crunchy.',
    definition_simple:'A sweet fruit you can eat.',
    example_sentences:['I eat an apple every morning.','The apple is red and shiny.','She gave an apple to her teacher.'],
    fill_in_the_blank:'I ate a red ___ for lunch.',
    use_it_now:'What colour apple do you like — red, green, or yellow?',
    related_words:['fruit','mango','banana','orange'], opposite:null, word_family:{},
    context_story:'Riya took a red apple from the basket. She bit into it — sweet and juicy!',
    memory_tip:'Apple starts with A — A is for Apple!',
    hindi_bridge:'सेब (seb) in Hindi — when you want to say seb in English, say apple!' },
  { id:'v002', word:'brave', image:'🦁', category:'describing', age_min:8, age_max:14, difficulty:2,
    definition:'Someone brave is not afraid to do hard or scary things.',
    definition_simple:'Not scared. Ready to try hard things.',
    example_sentences:['The brave firefighter saved the dog.','It is brave to speak in front of the class.','She was brave when she said sorry.'],
    fill_in_the_blank:'The ___ boy climbed the tall tree.',
    use_it_now:'Tell me about a time you were brave.',
    related_words:['courageous','bold','strong'], opposite:'cowardly', word_family:{noun:'bravery', adverb:'bravely'},
    context_story:'Arjun was scared of the dark but bravely found the torch. Everyone said he was brave.',
    memory_tip:'Think of a brave lion 🦁 — lions are brave and so are you!',
    hindi_bridge:'बहादुर (bahadur) in Hindi — brave person.' },
  { id:'v003', word:'curious', image:'🔍', category:'describing', age_min:10, age_max:16, difficulty:3,
    definition:'A curious person wants to learn and know more about things. They ask questions and explore.',
    definition_simple:'Wanting to learn more and ask questions.',
    example_sentences:['The curious student asked many questions.','She was curious about why the sky is blue.','A curious mind is a learning mind.'],
    fill_in_the_blank:'The ___ cat looked into every corner of the room.',
    use_it_now:'What is one thing you are curious about right now?',
    related_words:['inquisitive','eager','interested'], opposite:'uninterested', word_family:{noun:'curiosity', adverb:'curiously'},
    context_story:'Priya was so curious about stars that she read every book about space.',
    memory_tip:'Curious has "cure" inside it — being curious cures boredom!',
    hindi_bridge:'जिज्ञासु (jigyaasu) in Hindi — a person who always wants to know more.' },
  { id:'v004', word:'beautiful', image:'🌸', category:'describing', age_min:8, age_max:16, difficulty:1,
    definition:'Something beautiful looks or sounds very pleasing and nice. It makes you happy to see it.',
    definition_simple:'Very pretty or pleasing to see.',
    example_sentences:['The flowers in the garden are beautiful.','She has a beautiful smile.','What a beautiful sunset today!'],
    fill_in_the_blank:'The ___ butterfly had blue and gold wings.',
    use_it_now:'Look around you. What is one beautiful thing you can see right now?',
    related_words:['pretty','lovely','gorgeous','stunning'], opposite:'ugly', word_family:{noun:'beauty',adverb:'beautifully',verb:'beautify'},
    context_story:'Priya walked into the garden and saw flowers of every colour. "How beautiful!" she whispered.',
    memory_tip:'Beautiful = full of beauty!',
    hindi_bridge:'सुंदर (sundar) in Hindi — when you want to say sundar in English, say beautiful!' },
  { id:'v005', word:'grateful', image:'🙏', category:'emotions', age_min:9, age_max:16, difficulty:2,
    definition:'Grateful means feeling thankful for something kind that someone did for you.',
    definition_simple:'Feeling thankful for something good.',
    example_sentences:['She was grateful when her friend helped her.','I am grateful for my family and health.','He said thank you to show he was grateful.'],
    fill_in_the_blank:'She was ___ for the kind words her teacher said.',
    use_it_now:'Name three things you are grateful for today.',
    related_words:['thankful','appreciative','blessed'], opposite:'ungrateful', word_family:{noun:'gratitude',adverb:'gratefully'},
    context_story:'Arjun fell down. His friend ran to help. Later Arjun said, "I am so grateful you were there."',
    memory_tip:'Grateful sounds like "great-ful" — when you get something great, you feel grateful!',
    hindi_bridge:'आभारी (aabhaari) in Hindi — feeling thankful in your heart.' },
  { id:'v006', word:'patient', image:'⏳', category:'describing', age_min:9, age_max:16, difficulty:2,
    definition:'A patient person can wait calmly without getting angry. They stay calm even when things take time.',
    definition_simple:'Able to wait calmly without getting upset.',
    example_sentences:['A good teacher is patient with students who learn slowly.','Be patient — the bus will come soon.','She patiently waited in the queue for two hours.'],
    fill_in_the_blank:'The ___ gardener watered the seeds every day and waited for them to grow.',
    use_it_now:'Is it easy for you to be patient? When is it hardest to wait?',
    related_words:['calm','steady','composed','tolerant'], opposite:'impatient', word_family:{noun:'patience',adverb:'patiently'},
    context_story:'Riya fell many times learning to cycle. But she was patient and kept trying. After a week, she rode perfectly!',
    memory_tip:'Pa-tient — patience is the shelter you rest in while waiting!',
    hindi_bridge:'धैर्यवान (dhairyavaan) in Hindi — someone with dhairya (patience).' },
  { id:'v007', word:'discover', image:'🗺️', category:'actions', age_min:10, age_max:16, difficulty:2,
    definition:'To discover something means to find or learn it for the first time.',
    definition_simple:'To find something for the first time.',
    example_sentences:['Scientists discover new medicines every year.','She discovered a beautiful waterfall while hiking.','He discovered that he loved painting after trying it.'],
    fill_in_the_blank:'The explorer wanted to ___ new lands across the ocean.',
    use_it_now:'What is something new you discovered this week — a fact, a skill, or a place?',
    related_words:['find','explore','uncover','learn'], opposite:'ignore', word_family:{noun:'discovery'},
    context_story:'A girl dug in her garden and found an old coin. She had discovered a piece of history!',
    memory_tip:'Dis-cover — remove the cover and see what is underneath!',
    hindi_bridge:'खोज करना (khoj karna) in Hindi — when you make a khoj, you discover something!' },
  { id:'v008', word:'rain', image:'🌧️', category:'nature', age_min:7, age_max:12, difficulty:1,
    definition:'Rain is water that falls from clouds in small drops. It makes the ground wet and helps plants grow.',
    definition_simple:'Water that falls from the sky.',
    example_sentences:['The rain made the garden smell fresh and clean.','We played inside because of the heavy rain.','After the rain, a rainbow appeared in the sky.'],
    fill_in_the_blank:'The children danced in the warm summer ___.',
    use_it_now:'What do you like to do on a rainy day?',
    related_words:['shower','drizzle','storm','cloud','rainbow'], opposite:'sunshine', word_family:{adjective:'rainy',verb:'to rain'},
    context_story:'The plants looked dry. Then dark clouds came and it rained for an hour. The garden was happy again!',
    memory_tip:'Rain → Rainbow — rain always brings colour after it!',
    hindi_bridge:'बारिश (baarish) in Hindi — when you want to say baarish in English, say rain!' },
  { id:'v009', word:'friendship', image:'🤝', category:'abstract', age_min:10, age_max:16, difficulty:3,
    definition:'Friendship is the warm feeling between people who like and trust each other. Friends help each other.',
    definition_simple:'The bond between good friends who care for each other.',
    example_sentences:['True friendship means being there for someone in hard times.','Their friendship started on the first day of school.','Friendship is one of the most valuable things in life.'],
    fill_in_the_blank:'The ___ between Riya and Arjun grew stronger every year.',
    use_it_now:'Describe what makes a good friend. Use the word friendship in your answer.',
    related_words:['bond','companionship','loyalty','trust'], opposite:'rivalry', word_family:{noun:'friend',adjective:'friendly'},
    context_story:'Riya and Priya met in Class 1. They shared lunch and helped each other. Their friendship lasted many years.',
    memory_tip:'Friend + ship — friendship is a ship that carries you through life together!',
    hindi_bridge:'दोस्ती (dosti) in Hindi — when you want to say dosti in English, say friendship!' },
  { id:'v010', word:'school', image:'🏫', category:'world', age_min:6, age_max:12, difficulty:1,
    definition:'A school is a place where children go to learn. Teachers help students learn reading, writing, maths, and more.',
    definition_simple:'A place where children go to learn.',
    example_sentences:['I go to school from Monday to Friday.','Our school has a big library and a playground.','She loves school because she enjoys learning new things.'],
    fill_in_the_blank:'Every morning, he woke up early to get ready for ___.',
    use_it_now:'What is your favourite subject at school and why?',
    related_words:['class','lesson','teacher','classroom','education'], opposite:null, word_family:{adjective:'scholastic'},
    context_story:'On the first day of school, Arjun was nervous. His teacher smiled and said "Welcome!" Soon he made friends.',
    memory_tip:'School has the word "cool" inside — school is cool!',
    hindi_bridge:'विद्यालय (vidyalay) or स्कूल (school) in Hindi — both words are used in India!' },
]
