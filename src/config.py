from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_URL = "https://storage.googleapis.com/benchmarks-artifacts/chinook/Chinook.db"


def resolve_config_path(raw_path: str | Path, base_dir: Path) -> Path:
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = base_dir / candidate
    return candidate.resolve()


def load_settings() -> dict:
    load_dotenv(BASE_DIR / ".env", override=False)

    results_dir = BASE_DIR / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    runs_dir = results_dir / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    settings = {
        "base_dir": BASE_DIR,
        "openai_api_key": os.getenv("OPENAI_API_KEY", ""),
        "langchain_api_key": os.getenv("LANGCHAIN_API_KEY", ""),
        "langchain_project": os.getenv("LANGCHAIN_PROJECT", "sql-agent-benchmark"),
        "run_label": os.getenv("RUN_LABEL", "sql-agent-benchmark"),
        "model_name": os.getenv("MODEL_NAME", "gpt-4.1"),
        "judge_model_name": os.getenv("JUDGE_MODEL_NAME", "gpt-4o"),
        "chinook_db_path": resolve_config_path(os.getenv("CHINOOK_DB_PATH", BASE_DIR / "Chinook.db"), BASE_DIR),
        "chinook_db_url": os.getenv("CHINOOK_DB_URL", DEFAULT_DB_URL),
        "dataset_path": resolve_config_path(os.getenv("DATASET_PATH", BASE_DIR / "data" / "chinook_eval_dataset.json"), BASE_DIR),
        "results_dir": results_dir,
        "runs_dir": runs_dir,
        "top_k": int(os.getenv("TOP_K", "5")),
        "max_failure_examples": int(os.getenv("MAX_FAILURE_EXAMPLES", "5")),
    }

    if settings["langchain_api_key"]:
        os.environ.setdefault("LANGCHAIN_TRACING_V2", os.getenv("LANGCHAIN_TRACING_V2", "true"))
        os.environ.setdefault("LANGCHAIN_PROJECT", settings["langchain_project"])

    return settings


def validate_settings(settings: dict) -> None:
    if not settings["openai_api_key"]:
        raise ValueError("OPENAI_API_KEY is required. Add it to your environment or .env file.")
