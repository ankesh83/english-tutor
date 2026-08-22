/**
 * API client — mirrors frontend/api_client.py exactly.
 *
 * PLATFORM MIGRATION NOTE:
 * This file is 100% reusable in React Native with zero changes.
 * fetch() is available natively in React Native 0.72+.
 * Only change needed: update BACKEND_URL in constants/api.ts
 */

import { BACKEND_URL } from '../constants/api';

const base = (path: string) => `${BACKEND_URL}${path}`;

function authHeader(token?: string | null): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handleResponse<T>(res: Response): Promise<T | null> {
  if (res.ok) return res.json() as Promise<T>;
  return null;
}

// ── Auth ──────────────────────────────────────────────────────────────────────

export interface AuthResult {
  access_token: string;
  token_type: string;
  user_id: number;
  display_name: string;
  native_lang: string;
  avatar: string;
  age?: number;
}

export async function login(
  username: string,
  password: string,
): Promise<{ result: AuthResult | null; error: string }> {
  try {
    const form = new URLSearchParams({ username, password });
    const res = await fetch(base('/auth/login'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: form.toString(),
    });
    if (res.ok) return { result: await res.json(), error: '' };
    const data = await res.json().catch(() => ({}));
    return { result: null, error: data.detail ?? 'Login failed.' };
  } catch {
    return { result: null, error: 'Cannot reach the server. Is the backend running?' };
  }
}

export async function register(
  username: string,
  display_name: string,
  password: string,
  avatar = 'bear',
  native_lang = 'hi',
  age?: number,
): Promise<{ result: AuthResult | null; error: string }> {
  try {
    const res = await fetch(base('/auth/register'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, display_name, password, avatar, native_lang, ...(age ? { age } : {}) }),
    });
    if (res.ok) return { result: await res.json(), error: '' };
    const data = await res.json().catch(() => ({}));
    return { result: null, error: data.detail ?? 'Registration failed.' };
  } catch {
    return { result: null, error: 'Cannot reach the server. Is the backend running?' };
  }
}

// ── Users ─────────────────────────────────────────────────────────────────────

export interface LevelProgress {
  level: number;
  unlocked: boolean;
  best_score: number;
  attempts: number;
  completed: boolean;
}

export interface UserStats {
  total_xp: number;
  streak_days: number;
  total_attempts: number;
  levels_unlocked: number;
}

export interface PracticeResult {
  id: number;
  level: number;
  target_text: string;
  transcribed: string;
  phoneme_score: number;
  scorer_used: string;
  feedback_text: string;
  passed: boolean;
  created_at: string;
}

export async function getProgress(user_id: number, token: string): Promise<LevelProgress[]> {
  const res = await fetch(base(`/users/${user_id}/progress`), {
    headers: authHeader(token),
  });
  return res.ok ? res.json() : [];
}

export async function getStats(user_id: number, token: string): Promise<UserStats | null> {
  const res = await fetch(base(`/users/${user_id}/stats`), {
    headers: authHeader(token),
  });
  return handleResponse<UserStats>(res);
}

export async function getRecentResults(
  user_id: number,
  token: string,
  limit = 5,
): Promise<PracticeResult[]> {
  const res = await fetch(base(`/users/${user_id}/results?limit=${limit}`), {
    headers: authHeader(token),
  });
  return res.ok ? res.json() : [];
}

export async function createSession(
  user_id: number,
  token: string,
  level: number,
): Promise<number | null> {
  const res = await fetch(base(`/users/${user_id}/sessions`), {
    method: 'POST',
    headers: { ...authHeader(token), 'Content-Type': 'application/json' },
    body: JSON.stringify({ level }),
  });
  if (!res.ok) return null;
  const data = await res.json();
  return data.session_id ?? data.id ?? null;
}

export async function endSession(
  user_id: number,
  token: string,
  session_id: number,
): Promise<boolean> {
  const res = await fetch(base(`/users/${user_id}/sessions/${session_id}/end`), {
    method: 'PUT',
    headers: authHeader(token),
  });
  return res.ok;
}

// ── Curriculum ────────────────────────────────────────────────────────────────

export interface CurriculumItem {
  id: number;
  level: number;
  order_index: number;
  item_type: string;
  text: string;
  ipa: string;
  hindi_hint: string;
  difficulty: number;
  tags: string[];
  age_min?: number;
  age_max?: number;
}

export async function getCurriculumLevel(
  level: number,
  token: string,
  age?: number,
): Promise<CurriculumItem[]> {
  const params = age ? `?age=${age}` : ''
  const res = await fetch(base(`/curriculum/level/${level}${params}`), {
    headers: authHeader(token),
  });
  return res.ok ? res.json() : [];
}

export interface StorySentence {
  order: number;
  text: string;
  pause_after: string;
  focus_word: string;
  hindi_context: string;
}

export interface Story {
  id: string;
  title: string;
  image: string;
  difficulty: number;
  theme: string;
  sentence_count: number;
  sentences: StorySentence[];
}

export async function getStories(): Promise<Story[]> {
  const res = await fetch(base('/curriculum/stories'));
  return res.ok ? res.json() : [];
}

export interface GrammarWordBank {
  subject?: string[];
  verb?: string[];
  object?: string[];
  [key: string]: string[] | undefined;
}

export interface GrammarRule {
  id: string;
  label: string;
  example: string;
  hindi_note: string;
  slots: string[];
  word_bank: GrammarWordBank;
  difficulty: number;
}

export async function getGrammarRules(): Promise<GrammarRule[]> {
  const res = await fetch(base('/curriculum/grammar'));
  return res.ok ? res.json() : [];
}

export async function askFollowup(
  context: string,
  question: string,
): Promise<string | null> {
  try {
    const form = new FormData()
    form.append('context', context)
    form.append('question', question)
    const res = await fetch(base('/conversation/followup'), { method: 'POST', body: form })
    if (!res.ok) return null
    const data = await res.json()
    return data.answer ?? null
  } catch {
    return null
  }
}

export async function getPhonemeFeedback(
  targetText: string,
  result: AssessResult,
  level = 5,
): Promise<{ feedback: string; llm_available: boolean } | null> {
  try {
    const weak   = (result.phoneme_detail ?? []).filter(p => p.score < 80)
    const strong = (result.phoneme_detail ?? []).filter(p => p.score >= 80)
    const form = new FormData()
    form.append('target_text',    targetText)
    form.append('overall_score',  String(result.phoneme_score))
    form.append('accuracy_score', String(result.accuracy_score ?? result.phoneme_score))
    form.append('fluency_score',  String(result.fluency_score  ?? 0))
    form.append('completeness',   String(result.completeness   ?? 0))
    form.append('weak_sounds',    JSON.stringify(weak))
    form.append('strong_sounds',  JSON.stringify(strong))
    form.append('level',          String(level))
    const res = await fetch(base('/conversation/phoneme-feedback'), { method: 'POST', body: form })
    return res.ok ? res.json() : null
  } catch {
    return null
  }
}

// ── LLM Feedback ─────────────────────────────────────────────────────────────

export async function getLLMFeedback(
  prompt: string,
  userAnswer: string,
  level = 7,
  scoreResult?: AssessResult | null,
): Promise<{ feedback: string; llm_available: boolean; content_score: number } | null> {
  try {
    const form = new FormData();
    form.append('prompt', prompt);
    form.append('user_answer', userAnswer);
    form.append('level', String(level));
    if (scoreResult) {
      const weak   = (scoreResult.phoneme_detail ?? []).filter(p => p.score < 80);
      const strong = (scoreResult.phoneme_detail ?? []).filter(p => p.score >= 80);
      form.append('overall_score',  String(scoreResult.phoneme_score));
      form.append('accuracy_score', String(scoreResult.accuracy_score ?? scoreResult.phoneme_score));
      form.append('fluency_score',  String(scoreResult.fluency_score  ?? 0));
      form.append('completeness',   String(scoreResult.completeness   ?? 0));
      form.append('weak_sounds',    JSON.stringify(weak));
      form.append('strong_sounds',  JSON.stringify(strong));
    }
    const res = await fetch(base('/conversation/feedback'), { method: 'POST', body: form });
    return res.ok ? res.json() : null;
  } catch {
    return null;
  }
}

// ── Pronunciation ─────────────────────────────────────────────────────────────

export interface PhonemeDetail {
  phoneme: string;
  score: number;
  error_type: string;
}

export interface AssessResult {
  target_text: string;
  transcribed: string;
  phoneme_score: number;
  accuracy_score: number;
  fluency_score: number;
  completeness: number;
  scorer_used: string;
  phoneme_detail: PhonemeDetail[];
  feedback_text: string;
  passed: boolean;
  azure_seconds_remaining: number | null;
}

export async function assessPronunciation(
  audioBlob: Blob,
  target_text: string,
  level: number,
  user_id?: number | null,
  token?: string | null,
): Promise<AssessResult | null> {
  try {
    const form = new FormData();
    form.append('audio', audioBlob, 'recording.wav');
    form.append('target_text', target_text);
    form.append('level', String(level));
    if (user_id) form.append('user_id', String(user_id));

    const headers: Record<string, string> = {};
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const res = await fetch(base('/pronunciation/assess'), {
      method: 'POST',
      headers,
      body: form,
    });
    return handleResponse<AssessResult>(res);
  } catch {
    return null;
  }
}

export async function transcribeAudio(audioBlob: Blob): Promise<string> {
  try {
    const form = new FormData();
    form.append('audio', audioBlob, 'recording.wav');
    const res = await fetch(base('/pronunciation/transcribe'), { method: 'POST', body: form });
    if (!res.ok) return '';
    const data = await res.json();
    return data.transcribed ?? '';
  } catch {
    return '';
  }
}

export async function getTTSAudio(
  text: string,
  mode: 'normal' | 'slow' | 'syllable' = 'normal',
  lang = 'en-US',
): Promise<Blob | null> {
  try {
    const params = new URLSearchParams({ text, lang, mode });
    const res = await fetch(base(`/pronunciation/tts?${params.toString()}`));
    if (!res.ok) return null;
    return res.blob();
  } catch {
    return null;
  }
}

// ── Conversation ──────────────────────────────────────────────────────────────

export interface ConversationTurn {
  tara_response: string;
  transcribed: string;
  pronunciation_score: number;
  suggestion: string;
  turn_number: number;
}

export async function conversationTurn(
  scenario_id: string,
  turn_number: number,
  history: object[],
  user_id: number,
  audioBlob?: Blob | null,
  text_input?: string,
): Promise<ConversationTurn | null> {
  try {
    const form = new FormData();
    form.append('scenario_id', scenario_id);
    form.append('turn_number', String(turn_number));
    form.append('conversation_history', JSON.stringify(history));
    form.append('user_id', String(user_id));
    if (audioBlob) form.append('audio', audioBlob, 'recording.wav');
    if (text_input) form.append('text_input', text_input);

    const res = await fetch(base('/conversation/turn'), {
      method: 'POST',
      body: form,
    });
    return handleResponse<ConversationTurn>(res);
  } catch {
    return null;
  }
}
