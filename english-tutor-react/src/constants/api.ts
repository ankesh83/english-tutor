/**
 * API constants — change BACKEND_URL when deploying to Azure.
 * In dev, Vite proxies /auth, /users, /pronunciation etc. to localhost:8000
 * so BACKEND_URL can be empty string (relative URLs work).
 *
 * For React Native migration: just change BACKEND_URL to "https://api.yourdomain.com"
 */
export const BACKEND_URL = import.meta.env.VITE_BACKEND_URL ?? '';

export const PASS_THRESHOLD = 80;

export const AVATARS = [
  { slug: 'bear',      emoji: '🐻', label: 'Bear'      },
  { slug: 'fox',       emoji: '🦊', label: 'Fox'       },
  { slug: 'panda',     emoji: '🐼', label: 'Panda'     },
  { slug: 'lion',      emoji: '🦁', label: 'Lion'      },
  { slug: 'frog',      emoji: '🐸', label: 'Frog'      },
  { slug: 'butterfly', emoji: '🦋', label: 'Butterfly' },
];

export const LEVEL_META = [
  { level: 1, name: 'Learn Letters',       icon: '🔤', subtitle: 'A to Z pronunciation' },
  { level: 2, name: 'Learn Words',         icon: '🍎', subtitle: 'First 26 key words'    },
  { level: 3, name: 'Build Vocabulary',    icon: '📚', subtitle: 'Words by topic & age'  },
  { level: 4, name: 'Read Sentences',      icon: '💬', subtitle: 'Short practice sentences' },
  { level: 5, name: 'Read Stories',        icon: '📖', subtitle: 'Stories + reading rules' },
  { level: 6, name: 'Grammar Game',        icon: '🎓', subtitle: 'Build sentences step by step' },
  { level: 7, name: 'Speak & Write',       icon: '✏️', subtitle: 'Express your own ideas' },
  { level: 8, name: 'Free Conversation',   icon: '🏆', subtitle: 'Talk with Tara freely'  },
];
