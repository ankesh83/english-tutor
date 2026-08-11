# Azure Speech Service — Free Account Setup Guide

This guide explains how to get a **free Azure Speech API key** for pronunciation scoring.

---

## Do I need to pay? Do I need a credit card?

| Question | Answer |
|---|---|
| Is the F0 (free) tier actually free? | **Yes** — 5 hours of speech per month, no charge |
| Do I need a credit card? | **Yes, but it is not charged** — Azure requires a card for identity verification when creating a free account. It will not be billed as long as you stay on the F0 tier. |
| What happens when 5 hours run out? | The app automatically falls back to SpeechBrain offline scoring (no Azure calls) |
| Do I need to upgrade to pay? | Only if you want more than 5 hrs/month. The app works fine on free tier. |

> **Note:** If you already have a Microsoft work/school account (e.g. Walmart account), you may be able to use it directly — skip to Step 2.

---

## Step 1 — Create a Microsoft / Azure Account

1. Go to: https://azure.microsoft.com/en-us/free
2. Click **"Start free"**
3. Sign in with an existing Microsoft account **or** create a new one
4. Complete identity verification:
   - Enter your phone number (SMS verification)
   - Enter credit card details — **for identity only, not charged**
5. You now have an Azure free account with $200 credit (valid 30 days) + free services forever

---

## Step 2 — Create a Speech Resource

1. Go to: https://portal.azure.com
2. Click **"Create a resource"** (top left `+` button)
3. Search: **"Speech"**
4. Select **"Speech"** (by Microsoft) → click **Create**
5. Fill in the form:

   | Field | Value |
   |---|---|
   | Subscription | Your free subscription |
   | Resource group | Create new → name it `english-tutor-rg` |
   | Region | **East US** (or your nearest) |
   | Name | `english-tutor-speech` (any name) |
   | **Pricing tier** | **F0 (Free)** ← IMPORTANT |

6. Click **Review + create** → **Create**
7. Wait ~30 seconds for deployment

---

## Step 3 — Get Your API Key

1. Go to your new Speech resource
2. In the left sidebar click **"Keys and Endpoint"**
3. You will see:
   - **KEY 1** — copy this (long string like `a1b2c3d4...`)
   - **Location/Region** — e.g. `eastus`

---

## Step 4 — Add to Your `.env` File

```bash
cd ~/IdeaProjects/english-tutor

# If you haven't created .env yet:
cp .env.example .env
```

Open `.env` and set:

```env
AZURE_SPEECH_KEY=paste_your_key_1_here
AZURE_SPEECH_REGION=eastus
```

> Replace `eastus` with whatever region you selected in Step 2.

---

## Step 5 — Verify It Works

Once the backend is running:

```bash
curl -X POST http://localhost:8000/pronunciation/assess \
  -F "audio=@/path/to/test.wav" \
  -F "target_text=apple" \
  -F "level=1"
```

A successful response looks like:
```json
{
  "phoneme_score": 82.3,
  "accuracy_score": 87.0,
  "fluency_score": 92.0,
  "completeness": 100.0,
  "transcribed": "apple",
  "scorer_used": "azure",
  "phoneme_detail": [
    { "phoneme": "æ", "score": 68.0, "error_type": "None" },
    { "phoneme": "p", "score": 95.0, "error_type": "None" },
    { "phoneme": "əl", "score": 88.0, "error_type": "None" }
  ],
  "passed": true
}
```

---

## Quota Tracking

The app automatically tracks your monthly Azure usage in `.azure_quota.json`:

```json
{
  "month": "2026-08",
  "seconds_used": 234.5,
  "exhausted": false
}
```

When `seconds_used` reaches **18,000 seconds (5 hours)**, the app:
- Logs a warning
- Sets `exhausted: true`
- Automatically switches to **SpeechBrain offline scorer** for the rest of the month
- Resets on the 1st of the next month

You will see `"scorer_used": "speechbrain"` in responses when this happens.
SpeechBrain gives an overall score only — no per-phoneme breakdown.

---

## Summary

```
Create Azure account (free) 
    → Create Speech resource (F0 tier, free)
    → Copy KEY 1 + Region
    → Paste into .env
    → pip install -r backend/requirements.txt  (off VPN)
    → uvicorn backend.app.main:app --reload --port 8000
    → Full pronunciation scoring + phoneme breakdown works ✅
```
