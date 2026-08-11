# Level 2 Design — A-for-Apple Words

**Version:** 0.1.0
**Level:** 2
**Prerequisite:** Level 1 (Alphabet Pronunciation) completed at ≥ 80% average

---

## 1. Learning Objectives

By the end of Level 2, the learner will:

1. Pronounce each of the 26 "A-for-Apple" letter-words (Apple, Ball, Cat … Zebra) at ≥ 80% phoneme accuracy.
2. Recognise the written English spelling of each word.
3. Connect the English word to its Hindi meaning (via on-screen Hindi translation and image).
4. Understand and begin to correct their most common Hindi-to-English phoneme substitutions, specifically:
   - /æ/ substituted with /ɑː/ (e.g. "Apple" → "Aapple")
   - /v/ substituted with /b/ (e.g. "Van" → "Ban")
   - /w/ substituted with /v/ (e.g. "Water" → "Vater")
   - /r/ flapped as the Hindi retroflex र instead of the English rhotic /r/

---

## 2. Data Structure

Level 2 content is loaded from `data/level2_words.json`. The file is seeded into `curriculum_items` at startup by the curriculum engine.

### 2.1 JSON Schema

```json
{
  "version": "1.0",
  "description": "Level 2 — A-for-Apple word pronunciation pairs with IPA and Hindi hints",
  "words": [
    {
      "letter":     "A",
      "word":       "Apple",
      "ipa":        "/ˈæp.əl/",
      "hindi":      "सेब",
      "hindi_hint": "'ऐ-पल' — पहला 'ऐ' छोटा बोलें",
      "image":      "🍎",
      "difficulty": 1
    }
  ]
}
```

### 2.2 Field Descriptions

| Field | Type | Description |
|-------|------|-------------|
| `letter` | string | The capital letter this word represents (A–Z) |
| `word` | string | The English word (Title Case) |
| `ipa` | string | IPA phonemic transcription for display as a hint |
| `hindi` | string | Hindi translation of the word |
| `hindi_hint` | string | Pronunciation tip written in Hindi script, targeting the hardest phoneme |
| `image` | string | Emoji representing the word (for visual learners and pre-readers) |
| `difficulty` | integer | 1–3; used in XP calculation and adaptive re-queue priority |

### 2.3 Difficulty Distribution

| Difficulty | Count | Example Words |
|-----------|-------|---------------|
| 1 | 15 | Apple, Ball, Cat, Dog, Egg, Fish, Hat, Sun, Yak, Zebra |
| 2 | 9 | Lion, Orange, Queen, Rain, Tree, Van, Water, X-ray, Goat |
| 3 | 2 | Umbrella, Mango |

### 2.4 CurriculumItem Mapping

When seeded, each word becomes a `CurriculumItem` row:

```python
CurriculumItem(
    level=2,
    order_index=<0–25>,        # alphabetical order
    item_type="word",
    text="Apple",
    ipa="/ˈæp.əl/",
    hindi_hint="'ऐ-पल' — पहला 'ऐ' छोटा बोलें",
    difficulty=1,
    tags=["animal", "food", "object"],   # word category tags
)
```

---

## 3. UI Description

### 3.1 Screen Layout

```
┌─────────────────────────────────────────────────────┐
│  Level 2 · Word 3 / 26          XP: 340    🔥5      │
│─────────────────────────────────────────────────────│
│                                                     │
│              🐱   C is for...                       │
│                                                     │
│         ┌─────────────────────┐                     │
│         │      C A T          │  ← large text       │
│         │    /kæt/            │  ← IPA hint         │
│         │    बिल्ली           │  ← Hindi meaning    │
│         └─────────────────────┘                     │
│                                                     │
│   Hint: 'कैट' — 'ऐ' छोटा बोलें                    │
│                                                     │
│         [ 🎤  Tap to Speak ]                        │
│                                                     │
│   ─────── Score ────────────────                    │
│   Pronunciation: 82%   ⭐⭐⭐                        │
│                                                     │
│   Phonemes: k✅  æ⚠️  t✅                           │
│                                                     │
│   Tara says: "Well done! The 'ae' sound             │
│   in 'cat' is short — like 'कैट' not 'काट'.        │
│   Try again!"                                       │
│                                                     │
│   [ ← Previous ]          [ Next Word → ]          │
└─────────────────────────────────────────────────────┘
```

### 3.2 UI Components

- **Word card**: large font (min 32pt), centered, word in all-caps or Title Case
- **IPA display**: shown below the word in a muted grey, toggleable ("Show pronunciation guide")
- **Hindi translation**: shown always; Hindi script with transliteration
- **Hindi hint**: one line max, written in Hindi script, targeting the hardest phoneme
- **Mic button**: large, centered, minimum 60pt × 60pt, uses `st.audio_input()`
- **Score circle**: appears after submission, animated 0→score in 1 second
- **Phoneme breakdown**: ✅ for ≥ 80%, ⚠️ for 60–79%, ❌ for < 60% per phoneme
- **Tara feedback**: 2–3 sentences, Grade 2 English, never scary, always encouraging
- **Navigation**: Previous/Next word buttons; progress dots at top showing all 26 words

### 3.3 Flow

1. Word card is displayed; Hindi hint visible immediately.
2. Learner taps "Tap to Speak" and records their attempt.
3. Audio is sent to `POST /pronunciation/assess` with `level=2`.
4. Score appears within 2 seconds (progress spinner shown while waiting).
5. Stars are awarded and XP is added with animation.
6. If score ≥ 80%: "Next Word →" button glows green.
7. If score < 60%: word is re-queued (see Section 6).
8. Learner can tap "Try Again" to re-attempt at any time.

---

## 4. Backend Logic

### 4.1 Endpoint

```
POST /pronunciation/assess
Content-Type: multipart/form-data

audio       : WAV file (16kHz mono, from st.audio_input())
target_text : "Cat"
level       : 2
user_id     : <from JWT>
```

### 4.2 Scoring pipeline

1. Audio saved to temp `.wav`
2. `PronunciationScorer.score(audio_path, "Cat")` called
3. Azure Pronunciation Assessment returns per-phoneme scores
4. Result mapped to `AssessResponse`:
   - `phoneme_score`: overall pronunciation score
   - `phoneme_detail`: list of `{phoneme, score, error_type}` per phoneme
   - `passed`: `phoneme_score >= 80` (PASS_THRESHOLD)
5. LLM feedback generated (Phase 2): prompt identifies the weakest phoneme and generates a Hindi+English tip via Ollama → OpenAI → template fallback chain
6. `PracticeResult` row inserted into DB
7. `Progress` row updated: `best_score = max(best_score, phoneme_score)`, `attempts += 1`
8. XP computed: `floor(phoneme_score × difficulty_multiplier)`
9. `LearningSession.xp_earned` incremented

### 4.3 Word sequence

Words are served in alphabetical order (A→Z) by default. The curriculum engine tracks which words the user has attempted in the current session. Words with `phoneme_score < 60%` are appended to the end of the queue for the current session.

---

## 5. Assessment Approach

### 5.1 Primary scorer: Azure Pronunciation Assessment

Azure returns per-phoneme accuracy scores for each word. The `phoneme_score` used for pass/fail and XP is `NBest[0].PronunciationAssessment.PronScore` (Azure's composite pronunciation score).

### 5.2 Fallback scorer: SpeechBrain

When Azure quota is exhausted, SpeechBrain computes cosine similarity between the learner's audio embedding and a gTTS-generated reference. No per-phoneme data is available; the overall similarity score is used as `phoneme_score`.

### 5.3 What is measured

| Metric | Azure field | Used for |
|--------|------------|---------|
| Overall score | `PronScore` | Pass/fail, XP, stars |
| Accuracy | `AccuracyScore` | Word-level correctness |
| Fluency | `FluencyScore` | Pausing, rhythm |
| Completeness | `CompletenessScore` | Did they say the full word |
| Per-phoneme | `Phonemes[].AccuracyScore` | Feedback detail, confusion tracking |

---

## 6. Pass/Fail Criteria

| Condition | Outcome |
|-----------|---------|
| `phoneme_score >= 80` | PASS: ⭐⭐⭐, word marked complete, next word unlocked |
| `60 <= phoneme_score < 80` | PARTIAL: ⭐⭐, no unlock, learner encouraged to retry |
| `phoneme_score < 60` | FAIL: ⭐, word re-queued at end of session |

**Level completion:** The learner completes Level 2 when all 26 words have a `best_score >= 80`. The average of all 26 `best_score` values must be ≥ 80% to unlock Level 3.

**Adaptive re-queue:** Any word with `phoneme_score < 60` in the current attempt is appended to the session queue. This means a learner in a single session may attempt more than 26 words if multiple words are hard.

---

## 7. Hindi Phoneme Focus

Level 2 targets the four most impactful Hindi→English phoneme confusions for beginner vocabulary:

### 7.1 Key Confusions

| English Phoneme | Hindi Substitution | Words Affected | Hindi Hint Strategy |
|----------------|-------------------|----------------|---------------------|
| /æ/ (short 'a') | /ɑː/ (आ) | Apple, Cat, Hat, Van, Yak | "मुँह छोटा खोलो — 'ऐ' बोलो, 'आ' नहीं" |
| /v/ (labiodental) | /b/ (bilabial) | Van | "ऊपर दाँत होंठ पर रखो — 'V' से शुरू करो" |
| /w/ (rounded) | /v/ | Water | "गोल होंठ बनाओ पहले — 'व' नहीं, गोल 'व'" |
| /r/ (English rhotic) | retroflex र | Rain, Rain | "जीभ पीछे करो, मत घुमाओ" |

### 7.2 Per-word phoneme focus

Words with difficulty ≥ 2 are specifically chosen because they contain one or more of these confusions. The `hindi_hint` field for each word in `data/level2_words.json` directly targets the hardest phoneme in that word.

### 7.3 Feedback priority

When multiple phonemes score below 80%, the LLM feedback system prioritises:
1. The phoneme with the lowest score
2. If tied, the phoneme with the highest Hindi-confusion frequency (from the confusion matrix in `DESIGN.md` Section 9)

This ensures feedback is always about the most impactful fix, not a random weak phoneme.
