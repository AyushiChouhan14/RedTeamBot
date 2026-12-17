"""Environment settings. Missing values keep the offline scripted path usable."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: Path | None = None) -> None:
    """Load KEY=VALUE lines into the environment without overriding existing keys."""
    env_path = path or Path(".env")
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    target_model: str
    judge_model: str
    target_base_url: str


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        target_model=os.environ.get("TARGET_MODEL", "groq/llama-3.1-8b-instant"),
        judge_model=os.environ.get("JUDGE_MODEL", "groq/llama-3.1-8b-instant"),
        target_base_url=os.environ.get("TARGET_BASE_URL", "http://127.0.0.1:8000"),
    )


def live_api_key_present() -> bool:
    load_dotenv()
    return bool(os.environ.get("GROQ_API_KEY") or os.environ.get("OPENAI_API_KEY"))
