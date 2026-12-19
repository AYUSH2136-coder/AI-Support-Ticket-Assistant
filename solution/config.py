"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AppConfig:
    """Immutable runtime configuration for the ticket assistant."""

    candidate_name: str
    index_dir: Path
    modules_dir: Path
    llm_provider: str
    llm_model: str
    llm_api_key: str | None
    llm_base_url: str | None
    llm_input_cost_per_1m: float
    llm_output_cost_per_1m: float

    @property
    def llm_enabled(self) -> bool:
        """Return True only when an external LLM provider and API key are configured."""
        return self.llm_provider.lower() not in ("", "none", "off") and bool(self.llm_api_key)


def load_config() -> AppConfig:
    """Load configuration from `.env` (if present) and process environment variables."""
    load_dotenv(REPO_ROOT / ".env", override=False)

    raw_index = os.getenv("INDEX_DIR", "index").strip() or "index"
    index_dir = Path(raw_index)
    if not index_dir.is_absolute():
        index_dir = REPO_ROOT / index_dir

    provider = os.getenv("LLM_PROVIDER", "none").strip().lower() or "none"
    default_model = "deterministic-baseline" if provider == "none" else "gpt-4o-mini"
    model = os.getenv("LLM_MODEL", default_model).strip() or default_model
    api_key = os.getenv("LLM_API_KEY", "").strip() or None
    base_url = os.getenv("LLM_BASE_URL", "").strip() or None

    return AppConfig(
        candidate_name=os.getenv("CANDIDATE_NAME", "Ayush Pradhan").strip() or "Candidate Name",
        index_dir=index_dir,
        modules_dir=REPO_ROOT / "data" / "modules",
        llm_provider=provider,
        llm_model=model,
        llm_api_key=api_key,
        llm_base_url=base_url,
        llm_input_cost_per_1m=float(os.getenv("LLM_INPUT_COST_PER_1M", "0.0") or 0.0),
        llm_output_cost_per_1m=float(os.getenv("LLM_OUTPUT_COST_PER_1M", "0.0") or 0.0),
    )
