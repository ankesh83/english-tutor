# Level 3 Design — Core Vocabulary Ladder

**Version:** 0.1.0
**Level:** 3
**Prerequisite:** Level 2 completed at ≥ 80% average

---

## 1. Learning Objectives

By the end of Level 3, the learner will:

1. Pronounce 32 core vocabulary words (10 action verbs, 6 family words, 6 colors, 10 number words) at ≥ 80% phoneme accuracy.
2. Understand each word in context via a simple example sentence (e.g. "Go to school.").
3. Associate words with their Hindi equivalents and begin using words in isolation spontaneously.
4. Progress through 4 unlockable tiers, each building on the previous tier's vocabulary.
5. Begin to correct Hindi-to-English confusions for /θ/ (three), /ð/ (mother, father), and /ɪ/ vs /iː/ (sit vs sleep).

---

## 2. Data Structure

Level 3 content is loaded from `data/level3_vocab.json`. It is structured as four sequential tiers.

### 2.1 JSON Schema

```json
{
  "version": "1.0",
  "description": "Level 3 — Ladder vocabulary grouped by difficulty tier",
  "tiers": [
    {
      "tier": 1,
      "label": "Action Words",
      "words": [
        {
          "word":     "Go",
          "ipa":      "/ɡoʊ/",
          "hindi":    "जाओ",
          "sentence": "Go to school.",
          "image":    "🚶"
        }
      ]
    }
  ]
}
```

### 2.2 Tier Structure

| Tier | Label | Word Count | Difficulty | Unlock Condition |
|------|-------|-----------|-----------|-----------------|
| 1 | Action Words | 10 | 1 | Level 2 completed ≥ 80% |
| 2 | People & Family | 6 | 2 | Tier 1 completed ≥ 80% |
| 3 | Colors | 6 | 2 | Tier 2 completed ≥ 80% |
| 4 | Numbers 1–10 | 10 | 3 | Tier 3 completed ≥ 80% |

**Total words:** 32

### 2.3 Word Lists by Tier

**Tier 1 — Action Words (10 words):**
Go, Come, Sit, Stand, Run, Stop, Eat, Drink, Sleep, Play

**Tier 2 — People & Family (6 words):**
Mother, Father, Baby, Boy, Girl, Friend

**Tier 3 — Colors (6 words):**
Red, Blue, Green, Yellow, White, Black

**Tier 4 — Numbers 1–10 (10 words):**
One, Two, Three, Four, Five, Six, Seven, Eight, Nine, Ten

### 2.4 Field Descriptions

| Field | Type | Description |
|-------|------|-------------|
| `tier` | integer | Tier number (1–4) |
| `label` | string | Human-readable tier name |
| `word` | string | The English word (Title Case) |
| `ipa` | string | IPA phonemic transcription |
| `hindi` | string | Hindi translation |
| `sentence` | string | Example sentence using the word (3–5 words) |
| `image` | string | Emoji for visual association |

Note: Tier-level difficulty (1, 2, or 3) is set when seeding `CurriculumItem` rows, not stored in the JSON itself. All words within a tier share the same difficulty value.

### 2.5 CurriculumItem Mapping

```python
CurriculumItem(
    level=3,
    order_index=<tier_start_index + word_index>,
    item_type="word",
    text="Mother",
    ipa="/ˈmʌð.ər/",
    hindi_hint="'मदर' — /ð/ जीभ दाँतों के बीच — नरम 'द'",
    difficulty=2,          # Tier 2 difficulty
    tags=["family", "people"],
)
```

---

## 3. UI Description

### 3.1 Tier Selection Screen

The Level 3 entry screen shows a "Vocabulary Ladder" with 4 rungs:

```
┌──────────────────────────────────────────────────┐
│  Level 3 · Core Vocabulary Ladder                │
│                                                  │
│  ┌──────────────────────────────────────────┐    │
│  │  Tier 4: Numbers 1–10  🔒 (locked)       │    │
│  ├──────────────────────────────────────────┤    │
│  │  Tier 3: Colors        🔒 (locked)       │    │
│  ├──────────────────────────────────────────┤    │
│  │  Tier 2: Family        ✅ 88% · ⭐⭐⭐    │    │
│  ├──────────────────────────────────────────┤    │
│  │  Tier 1: Action Words  ▶ IN PROGRESS     │    │
│  └──────────────────────────────────────────┘    │
│                                                  │
│  [ Continue → Tier 1 ]                           │
└──────────────────────────────────────────────────┘
```

Locked tiers show a padlock icon. Completed tiers show best score and star rating. The "Continue" button takes the learner to the first incomplete tier.

### 3.2 Word Practice Screen (same structure as Level 2)

```
┌─────────────────────────────────────────────────┐
│  Tier 1: Action Words · 7 / 10       XP: 450    │
│─────────────────────────────────────────────────│
│                                                 │
│              🏃   Action Word                   │
│                                                 │
│         ┌────────────────────┐                  │
│         │    R U N           │                  │
│         │   /rʌn/            │                  │
│         │   दौड़ो            │                  │
│         └────────────────────┘                  │
│                                                 │
│   Example: "Run fast!"                          │
│                                                 │
│         [ 🎤  Tap to Speak ]                    │
│                                                 │
│   Score: 91%  ⭐⭐⭐  +91 XP                    │
│                                                 │
│   [ ← Back ]              [ Next Word → ]      │
└─────────────────────────────────────────────────┘
```

Key differences from Level 2:
- Example sentence always shown below the word card
- Tier progress bar shown (e.g. "7 / 10")
- After completing all words in a tier, a "Tier Complete!" celebration screen is shown before unlocking the next tier

### 3.3 Tier Completion Screen

After all words in a tier are completed at ≥ 80%:

```
┌─────────────────────────────────────────┐
│  🎉 Tier 1 Complete!                    │
│                                         │
│  Action Words                           │
│  Average Score: 86%   ⭐⭐⭐            │
│  XP Earned: +860                        │
│                                         │
│  Tier 2: People & Family  🔓 UNLOCKED! │
│                                         │
│  [ Continue to Tier 2 → ]              │
└─────────────────────────────────────────┘
```

---

## 4. Backend Logic

### 4.1 Tier unlock logic

```python
def get_tier_unlock_status(user_id: int, level: int = 3) -> dict:
    """
    Returns unlock status for each tier in Level 3.
    A tier is unlocked if the previous tier has been completed
    (all words have best_score >= PASS_THRESHOLD).
    """
    tier_ranges = {
        1: (0, 9),    # order_index 0–9
        2: (10, 15),  # order_index 10–15
        3: (16, 21),  # order_index 16–21
        4: (22, 31),  # order_index 22–31
    }
    # Query best_score for each item, check all >= 80
    # Tier 1 is always unlocked (Level 2 is the prerequisite)
```

### 4.2 Adaptive re-queue across tiers

Within a tier, any word scoring below 60% is re-queued to the end of the current tier's word list. Re-queued words do not block tier completion — a tier completes when all words have `best_score >= 80`, regardless of how many attempts it took.

### 4.3 Progress tracking

Each tier maps to a `sub_level` string in the `Progress` table:

| Tier | sub_level value |
|------|----------------|
| 1 | `"level3_tier1"` |
| 2 | `"level3_tier2"` |
| 3 | `"level3_tier3"` |
| 4 | `"level3_tier4"` |

Level 3 as a whole completes when all four tier `Progress` rows have `best_score >= 80`.

---

## 5. Assessment Approach

Assessment uses the same `PronunciationScorer` pipeline as Level 2 (Azure primary, SpeechBrain fallback). The `target_text` sent to the scorer is the single word (e.g. `"Mother"`), not the example sentence.

Example sentences are displayed for context but are NOT scored in Level 3. Sentence scoring begins in Level 4.

### 5.1 Scoring for single words

Same as Level 2: Azure returns per-phoneme `AccuracyScore`. The `PronScore` composite is used as `phoneme_score`.

### 5.2 Tier difficulty multipliers

| Tier | Difficulty | XP Multiplier |
|------|-----------|---------------|
| 1 | 1 | 1.00× |
| 2 | 2 | 1.25× |
| 3 | 2 | 1.25× |
| 4 | 3 | 1.50× |

---

## 6. Pass/Fail Criteria

Same thresholds as Level 2 (consistent with `DESIGN.md` Section 2.2 and 10):

| Score | Outcome |
|-------|---------|
| ≥ 80% | PASS: ⭐⭐⭐, word marked complete |
| 60–79% | PARTIAL: ⭐⭐, no completion, retry encouraged |
| < 60% | FAIL: ⭐, word re-queued in current tier |

**Tier completion:** All words in a tier must have `best_score >= 80`.
**Level 3 completion:** All 4 tiers completed.
**Level 4 unlock:** Level 3 average best_score across all 32 words ≥ 80%.

---

## 7. Hindi Phoneme Focus

Level 3 introduces three new phoneme challenges not present in Level 2:

| English Phoneme | Hindi Substitution | Words Affected | Hindi Hint |
|----------------|-------------------|----------------|-----------|
| /θ/ (voiceless dental fricative) | /t/ or /d/ | Three | "जीभ दाँतों के बीच रखो — हवा बाहर आने दो" |
| /ð/ (voiced dental fricative) | /d/ | Mother, Father | "जीभ दाँतों के बीच — गुनगुनाते हुए बोलो" |
| /ɪ/ (short 'i') | /iː/ (long ई) | Sit, Drink, Six | "छोटी 'इ' — बहुत जल्दी बोलो, रुको मत" |

Additionally, Level 3 reinforces the Level 2 challenges:
- /æ/ in Black, Stand, Play (Hindi substitutes /ɑː/)
- /r/ rhotic in Run, Red, Green, Three, Friend (Hindi uses retroflex flap)

The `hindi_hint` field for each word (seeded into `CurriculumItem.hindi_hint`) directly addresses these confusions. LLM feedback in Phase 2 is prioritised to target the highest-impact phoneme mismatch per attempt.
