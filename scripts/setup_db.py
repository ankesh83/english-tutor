"""
setup_db.py — Initialise database schema and seed curriculum items.
Run once before first launch: python scripts/setup_db.py
Safe to re-run — will not duplicate existing items.
"""

import json
import sys
import os
from pathlib import Path

# Works in both local (scripts/ → ../backend/app) and Docker (/app/scripts/ → /app/app)
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_script_dir, "..", "backend"))  # local
sys.path.insert(0, os.path.join(_script_dir, ".."))             # Docker: /app

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.db.models import Base, CurriculumItem

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR     = PROJECT_ROOT / "data"

DATABASE_URL = (
    os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT}/english_tutor.db")
    .replace("sqlite+aiosqlite", "sqlite")        # async sqlite → sync sqlite
    .replace("postgresql+asyncpg", "postgresql")  # async postgres → sync postgres
)


def _seed(session: Session, items: list[dict]):
    """Insert items that don't already exist (idempotent)."""
    inserted = 0
    for item in items:
        exists = session.execute(
            select(CurriculumItem).where(
                CurriculumItem.level == item["level"],
                CurriculumItem.text  == item["text"],
            )
        ).scalar_one_or_none()
        if not exists:
            session.add(CurriculumItem(**item))
            inserted += 1
    session.commit()
    return inserted


def seed_level1(session: Session) -> int:
    data = json.loads((DATA_DIR / "alphabets.json").read_text())["alphabets"]
    items = [
        dict(
            level=1,
            order_index=i,
            item_type="alphabet",
            text=a["letter"],
            ipa=a.get("ipa", ""),
            hindi_hint=a.get("hindi_hint", ""),
            difficulty=1,
            tags=["alphabet"],
            age_min=6,
            age_max=16,
        )
        for i, a in enumerate(data)
    ]
    return _seed(session, items)


def seed_level2(session: Session) -> int:
    data = json.loads((DATA_DIR / "level2_words.json").read_text())["words"]
    items = [
        dict(
            level=2,
            order_index=i,
            item_type="word",
            text=w["word"],
            ipa=w.get("ipa", ""),
            hindi_hint=w.get("hindi_hint", ""),
            difficulty=w.get("difficulty", 1),
            tags=["word", f"letter_{w['letter']}"],
            age_min=6,
            age_max=10,
        )
        for i, w in enumerate(data)
    ]
    return _seed(session, items)


def seed_level3(session: Session) -> int:
    tiers = json.loads((DATA_DIR / "level3_vocab.json").read_text())["tiers"]
    # Tier-based age ranges:
    # Tier 1 (Action Words): age_min=6, age_max=10
    # Tier 2 (People):       age_min=6, age_max=10
    # Tier 3 (Colors):       age_min=6, age_max=9
    # Tier 4 (Numbers):      age_min=6, age_max=9
    tier_age = {
        1: (6, 10),
        2: (6, 10),
        3: (6, 9),
        4: (6, 9),
    }
    items = []
    order = 0
    for tier in tiers:
        tier_label = tier["label"].lower().replace(" ", "_")
        age_min, age_max = tier_age.get(tier["tier"], (6, 16))
        for w in tier["words"]:
            items.append(dict(
                level=3,
                order_index=order,
                item_type="word",
                text=w["word"],
                ipa=w.get("ipa", ""),
                hindi_hint=w.get("hindi", ""),
                difficulty=tier["tier"],
                tags=["vocab", tier_label],
                age_min=age_min,
                age_max=age_max,
            ))
            order += 1
    return _seed(session, items)


def seed_level4(session: Session) -> int:
    data = json.loads((DATA_DIR / "sentences.json").read_text())["sentences"]
    def _l4_age_min(diff: int) -> int:
        if diff <= 2:
            return 6
        if diff <= 4:
            return 8
        return 10
    items = [
        dict(
            level=4,
            order_index=i,
            item_type="sentence",
            text=s["text"],
            ipa=s.get("ipa", ""),
            hindi_hint=s.get("hindi_hint", ""),
            difficulty=s.get("difficulty", 1),
            tags=["sentence"] + s.get("focus_phonemes", []),
            age_min=_l4_age_min(s.get("difficulty", 1)),
            age_max=16,
        )
        for i, s in enumerate(data)
    ]
    return _seed(session, items)


def seed_level5(session: Session) -> int:
    stories = json.loads((DATA_DIR / "stories.json").read_text())["stories"]
    def _l5_age_min(diff: int) -> int:
        if diff == 1:
            return 6
        if diff == 2:
            return 8
        return 10
    items = [
        dict(
            level=5,
            order_index=i,
            item_type="story",
            text=s["title"],
            ipa="",
            hindi_hint="",
            difficulty=s.get("difficulty", 1),
            tags=["story", s.get("theme", "")],
            age_min=_l5_age_min(s.get("difficulty", 1)),
            age_max=16,
        )
        for i, s in enumerate(stories)
    ]
    return _seed(session, items)


def seed_level6(session: Session) -> int:
    rules = json.loads((DATA_DIR / "grammar_rules.json").read_text())["rules"]
    items = [
        dict(
            level=6,
            order_index=i,
            item_type="grammar",
            text=r["label"],
            ipa="",
            hindi_hint=r.get("hindi_note", ""),
            difficulty=r.get("difficulty", 1),
            tags=["grammar"],
            age_min=12,
            age_max=16,
        )
        for i, r in enumerate(rules)
    ]
    return _seed(session, items)


def seed_level7(session: Session) -> int:
    prompts = json.loads((DATA_DIR / "paragraph_prompts.json").read_text())["prompts"]
    items = [
        dict(
            level=7,
            order_index=i,
            item_type="paragraph",
            text=p["prompt"],
            ipa="",
            hindi_hint=p.get("hindi_prompt", ""),
            difficulty=p.get("difficulty", 1),
            tags=["paragraph"],
            age_min=12,
            age_max=16,
        )
        for i, p in enumerate(prompts)
    ]
    return _seed(session, items)


def seed_level8(session: Session) -> int:
    scenarios = json.loads((DATA_DIR / "conversation_scenarios.json").read_text())["scenarios"]
    items = [
        dict(
            level=8,
            order_index=i,
            item_type="conversation",
            text=s["title"],
            ipa="",
            hindi_hint="",
            difficulty=s.get("difficulty", 1),
            tags=["conversation", s.get("theme", "")],
            age_min=12,
            age_max=16,
        )
        for i, s in enumerate(scenarios)
    ]
    return _seed(session, items)


def main():
    print(f"Database : {DATABASE_URL}")
    engine = create_engine(DATABASE_URL, echo=False)
    Base.metadata.create_all(engine)
    print("✅ Tables created.")

    seeders = [
        ("Level 1 — Alphabets",         seed_level1),
        ("Level 2 — Words",              seed_level2),
        ("Level 3 — Vocabulary",         seed_level3),
        ("Level 4 — Sentences",          seed_level4),
        ("Level 5 — Stories",            seed_level5),
        ("Level 6 — Grammar",            seed_level6),
        ("Level 7 — Paragraphs",         seed_level7),
        ("Level 8 — Conversations",      seed_level8),
    ]

    with Session(engine) as session:
        for label, seeder in seeders:
            try:
                n = seeder(session)
                print(f"  {label}: {n} items seeded")
            except FileNotFoundError as e:
                print(f"  {label}: skipped ({e.filename} not found)")
            except Exception as e:
                print(f"  {label}: ERROR — {e}")

    print("\n✅ Database ready.")


if __name__ == "__main__":
    main()
