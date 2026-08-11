# Gamification Design — English Tutor App

**Version:** 0.1.0
**Consistent with:** `docs/DESIGN.md` Section 10

This document describes the full gamification system: XP calculation, star ratings, streaks, achievements, leaderboards, level badges, and the daily XP cap. All values here are the single source of truth for implementation; DESIGN.md Section 10 summarises the same system at a high level.

---

## 1. XP (Experience Points)

### 1.1 Formula

```
base_xp = score × difficulty_multiplier
difficulty_multiplier = 1.0 + (difficulty - 1) × 0.25
```

Where:
- `score` is the `phoneme_score` (0.0–100.0) returned by the pronunciation scorer
- `difficulty` is the `CurriculumItem.difficulty` field (integer 1–5)
- XP is always a non-negative integer (floor the result)

### 1.2 XP per difficulty level

| Difficulty | Multiplier | XP at score=80 | XP at score=100 |
|-----------|------------|----------------|-----------------|
| 1 | 1.00 | 80 | 100 |
| 2 | 1.25 | 100 | 125 |
| 3 | 1.50 | 120 | 150 |
| 4 | 1.75 | 140 | 175 |
| 5 | 2.00 | 160 | 200 |

### 1.3 XP by curriculum level (approximate, per session)

A session typically covers all items in a sub-level. The table below shows approximate XP for completing a sub-level with an 85% average score.

| Level | Description | Items | Avg Difficulty | Approx XP/session |
|-------|-------------|-------|----------------|-------------------|
| 1 | Alphabet Pronunciation | 26 | 1 | ~2,210 |
| 2 | A-for-Apple Words | 26 | 1.4 | ~3,094 |
| 3 | Core Vocabulary Ladder (per tier) | 6–10 | 1.5 | ~765–1,275 |
| 4 | Simple Sentences | 10 | 2.5 | ~1,488 |
| 5 | Short Stories | 7 stories × ~12 sentences | 3 | ~2,142 |
| 6 | Practical Grammar | 12 rules | 3 | ~1,530 |
| 7 | Sentence Construction | 15 prompts | 3.5 | ~2,231 |
| 8 | Advanced | varies | 4–5 | ~1,700–3,400 |

### 1.4 Daily XP Cap

To prevent gaming (e.g. rapid-fire replaying easy items):

```
MAX_DAILY_XP = 500
```

Once a user has earned 500 XP in a calendar day (UTC), subsequent attempts earn 0 XP until the next UTC midnight. The attempt is still scored and feedback is still given — only XP is withheld. The daily cap is stored per-user per-date in the `progress` table or a dedicated `daily_xp` table (implementation choice: a simple `daily_xp_date` + `daily_xp_earned` column on the `User` model is sufficient for Phase 1).

---

## 2. Star Rating

Stars are awarded per-attempt based on the `phoneme_score`:

| Score | Stars | Visual |
|-------|-------|--------|
| < 60% | 1 star | ⭐ |
| 60% – 79.9% | 2 stars | ⭐⭐ |
| ≥ 80% | 3 stars | ⭐⭐⭐ |

**Implementation note:** The star rating is computed client-side (or in the API response) and displayed immediately after scoring. The `passed` field in the API response corresponds to the 3-star threshold (≥ 80%), which is also the pass threshold for level unlock. The `Progress.best_score` column stores the best phoneme score across all attempts, which the UI converts to stars at render time.

---

## 3. Streak Tracking

### 3.1 Mechanics

- The `User` model stores `last_practice_date` (Date, UTC).
- On each completed practice attempt, the backend checks:
  - If `last_practice_date` is `today`: streak continues, no increment.
  - If `last_practice_date` is `yesterday`: increment `streak_days` by 1, update `last_practice_date`.
  - If gap > 1 day: reset `streak_days` to 1, update `last_practice_date`.
- "Day" boundary is midnight UTC.

### 3.2 Streak bonus XP

Streak bonuses are applied as a multiplier on the session's total XP (after the daily cap check):

| Streak (days) | Bonus Multiplier | Example (100 base XP) |
|---------------|------------------|-----------------------|
| 1–2 | 1.0× (no bonus) | 100 XP |
| 3–6 | 1.1× | 110 XP |
| 7–13 | 1.25× | 125 XP |
| 14–29 | 1.5× | 150 XP |
| 30+ | 2.0× | 200 XP |

The streak bonus is applied after daily-cap enforcement. If the learner has already hit the 500 XP cap, the streak bonus adds no XP.

### 3.3 Database columns needed

Add to the `User` model (Phase 2):

```python
streak_days        = Column(Integer, default=0)
last_practice_date = Column(Date, nullable=True)
daily_xp_date      = Column(Date, nullable=True)   # date when daily_xp_earned was last updated
daily_xp_earned    = Column(Integer, default=0)    # XP earned today (resets each new date)
total_xp           = Column(Integer, default=0)    # cumulative lifetime XP
```

---

## 4. Achievements

Achievements are one-time unlocks stored in an `achievements` table (or as a JSON array on the user record in Phase 1). Each achievement has an `achievement_id` (slug), a display name, a description, and an unlock condition checked server-side.

### 4.1 Achievement List

| # | ID | Display Name | Icon | Unlock Condition |
|---|----|-------------|------|-----------------|
| 1 | `first_word` | First Word! | 🌟 | Complete the first word in Level 2 |
| 2 | `streak_5` | 5-Day Streak! | 🔥 | Practice for 5 consecutive days |
| 3 | `streak_7` | 7-Day Streak! | 🔥🔥 | Practice for 7 consecutive days |
| 4 | `streak_30` | 30-Day Streak! | 🏆 | Practice for 30 consecutive days |
| 5 | `perfect_score` | Perfect Score! | 💯 | Score 100% on any single item |
| 6 | `level_up` | Level Up! | ⬆️ | Complete any level and unlock the next |
| 7 | `speed_reader` | Speed Reader | ⚡ | Complete a Level 5 story with fluency score ≥ 90% |
| 8 | `phoneme_master` | Phoneme Master | 🎤 | Score ≥ 90% on all 26 Level 2 words in a single session |
| 9 | `story_teller` | Story Teller | 📖 | Complete all 7 stories in Level 5 |
| 10 | `grammar_guru` | Grammar Guru | 📝 | Complete all 12 grammar rules in Level 6 with ≥ 80% |
| 11 | `conversation_star` | Conversation Star | 💬 | Complete a full 20-turn conversation in Level 8A |
| 12 | `all_levels` | All Levels Complete | 🎓 | Complete all levels 1–8 at ≥ 80% average |

### 4.2 Achievement data structure

```python
# In models.py (Phase 2)
class UserAchievement(Base):
    __tablename__ = "user_achievements"

    id              = Column(Integer, primary_key=True)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=False)
    achievement_id  = Column(String(64), nullable=False)   # slug from table above
    unlocked_at     = Column(DateTime, default=datetime.utcnow)
    xp_bonus        = Column(Integer, default=0)           # one-time XP awarded on unlock
```

### 4.3 Achievement XP bonuses

| Achievement | One-time XP Bonus |
|-------------|-------------------|
| First Word! | 50 |
| 5-Day Streak! | 100 |
| 7-Day Streak! | 150 |
| 30-Day Streak! | 500 |
| Perfect Score! | 100 |
| Level Up! | 200 |
| Speed Reader | 200 |
| Phoneme Master | 300 |
| Story Teller | 400 |
| Grammar Guru | 400 |
| Conversation Star | 500 |
| All Levels Complete | 1,000 |

Achievement XP bonuses do NOT count toward the daily cap — they are awarded separately as one-time rewards.

---

## 5. Level Badges

One badge is unlocked per level on first completion (i.e. average score ≥ 80% across all items in the level).

| Level | Badge Name | Icon | Unlock Condition |
|-------|-----------|------|-----------------|
| 1 | Alphabet Ace | 🔤 | Complete all 26 alphabet letters at ≥ 80% |
| 2 | Word Wizard | 📚 | Complete all 26 A-for-Apple words at ≥ 80% |
| 3 | Vocab Voyager | 🗺️ | Complete all 4 tiers in the vocabulary ladder at ≥ 80% |
| 4 | Sentence Starter | 💬 | Complete all simple sentences in Level 4 at ≥ 80% |
| 5 | Story Explorer | 📖 | Complete all 7 short stories at ≥ 80% |
| 6 | Grammar Guard | ⚖️ | Complete all 12 grammar rules at ≥ 80% |
| 7 | Paragraph Pioneer | ✍️ | Complete all 15 paragraph prompts at ≥ 80% |
| 8 | English Champion | 🏆 | Complete all Level 8 sub-levels at ≥ 80% |

Badges are displayed on the user's dashboard level map as overlays on completed level nodes. Locked badges are shown as greyed-out silhouettes to motivate completion.

---

## 6. Leaderboard

### 6.1 Rules

- Top 10 users by **weekly XP** (rolling 7-day window, resetting Monday 00:00 UTC)
- **Opt-in only**: users must explicitly join the leaderboard via a settings toggle
- No PII displayed: only `display_name` (chosen by parent at registration) and avatar emoji
- No email, username, or location is ever shown
- If fewer than 3 users are on the leaderboard, the leaderboard is hidden (to avoid showing a trivially small list)

### 6.2 Privacy rules (COPPA-compliant)

- Leaderboard defaults to **off** for all users
- Parental consent (Phase 2) is required before a child's score is shown
- The leaderboard shows only `display_name` + avatar + weekly XP — no other data
- Weekly XP on the leaderboard is wiped at the start of each week regardless of opt-in status

### 6.3 Implementation sketch

```python
# GET /progress/leaderboard
# Returns top 10 users by sum(learning_sessions.xp_earned) in the past 7 days
# Only users with leaderboard_opt_in=True are included

SELECT
    u.display_name,
    u.avatar,
    SUM(ls.xp_earned) AS weekly_xp
FROM learning_sessions ls
JOIN users u ON u.id = ls.user_id
WHERE ls.started_at >= NOW() - INTERVAL '7 days'
  AND u.leaderboard_opt_in = TRUE
GROUP BY u.id
ORDER BY weekly_xp DESC
LIMIT 10;
```

---

## 7. UI Notes

- Stars appear as an animated pop-in after each attempt (CSS animation, 0.5s)
- XP increment is shown as a floating "+XP" number that rises and fades
- Streak counter appears on the dashboard header: "🔥 5-day streak!"
- Achievements trigger a full-screen pop-up overlay with the badge icon and name
- Level badges are shown on the dashboard level map; hovering shows unlock date
- Daily XP progress bar (0–500) is shown on the dashboard so children can see how much XP remains today
