"""
App configuration — loaded once at startup via pydantic-settings.
All values come from environment variables / .env file.
"""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env lives in the project root (one level above backend/)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    # ── Azure Speech ──────────────────────────────────────────────────────────
    azure_speech_key: str = ""
    azure_speech_region: str = "eastus"
    # Free tier F0 = 5 hours (18 000 seconds) per calendar month
    azure_free_tier_seconds: int = 18_000

    # ── Ollama / local LLM ────────────────────────────────────────────────────
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # ── OpenAI ────────────────────────────────────────────────────────────────
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # ── Database ──────────────────────────────────────────────────────────────
    # Absolute path so backend/ cwd doesn't create a second DB in the wrong place
    database_url: str = f"sqlite+aiosqlite:///{_PROJECT_ROOT}/english_tutor.db"

    # ── Auth ──────────────────────────────────────────────────────────────────
    secret_key: str = "change_me_to_a_random_32_char_string_in_prod"
    access_token_expire_minutes: int = 10_080  # 7 days

    # ── App ───────────────────────────────────────────────────────────────────
    app_env: str = "development"
    whisper_model: str = "base"           # tiny | base | small | medium
    pass_threshold: int = 80              # % to unlock next level

    # ── Quota tracker file (persisted between restarts) ───────────────────────
    # Absolute path so it doesn't depend on cwd (backend/ vs project root)
    azure_quota_file: str = str(_PROJECT_ROOT / ".azure_quota.json")


@lru_cache
def get_settings() -> Settings:
    """Return the cached singleton Settings instance."""
    return Settings()
