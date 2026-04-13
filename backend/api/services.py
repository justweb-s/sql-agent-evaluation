from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from django.conf import settings as django_settings
from django.http import Http404
from django.utils.text import slugify

from src.benchmark import execute_benchmark
from src.config import load_settings, validate_settings
from src.datasets import DatasetValidationError, load_dataset_bundle


def _read_json_file(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _serialize_dataset(dataset_id: str, dataset_path: Path, source: str) -> dict:
    dataset_bundle = load_dataset_bundle(dataset_path)
    preview = [
        {
            "id": example.id,
            "question": example.question,
            "category": example.category,
            "difficulty": example.difficulty,
        }
        for example in dataset_bundle["examples"][:5]
    ]
    return {
        "id": dataset_id,
        "name": dataset_bundle["dataset_name"],
        "description": dataset_bundle["dataset_description"],
        "path": str(dataset_bundle["dataset_path"]),
        "source": source,
        "example_count": dataset_bundle["example_count"],
        "categories": dataset_bundle["categories"],
        "database_path": str(dataset_bundle["database_path"]) if dataset_bundle.get("database_path") else None,
        "database_url": dataset_bundle.get("database_url"),
        "preview": preview,
    }


def list_datasets() -> list[dict]:
    core_settings = load_settings()
    datasets = []

    default_dataset_path = Path(core_settings["dataset_path"])
    if default_dataset_path.exists():
        datasets.append(_serialize_dataset("default", default_dataset_path, "builtin"))

    datasets_dir = Path(django_settings.BENCHMARK_DATASETS_DIR)
    for dataset_path in sorted(datasets_dir.glob("*.json")):
        datasets.append(_serialize_dataset(dataset_path.stem, dataset_path, "uploaded"))

    return datasets


def get_dataset(dataset_id: str) -> dict:
    for dataset in list_datasets():
        if dataset["id"] == dataset_id:
            return dataset
    raise Http404(f"Dataset '{dataset_id}' not found.")


def save_uploaded_dataset(uploaded_file, requested_name: str = "") -> dict:
    datasets_dir = Path(django_settings.BENCHMARK_DATASETS_DIR)
    datasets_dir.mkdir(parents=True, exist_ok=True)

    original_name = Path(uploaded_file.name).stem
    base_name = requested_name.strip() or original_name or "dataset"
    safe_name = slugify(base_name) or "dataset"
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    target_path = datasets_dir / f"{safe_name}_{timestamp}.json"

    target_path.write_bytes(uploaded_file.read())

    try:
        return _serialize_dataset(target_path.stem, target_path, "uploaded")
    except DatasetValidationError:
        if target_path.exists():
            target_path.unlink()
        raise


def list_runs() -> list[dict]:
    core_settings = load_settings()
    runs_dir = Path(core_settings["runs_dir"])
    if not runs_dir.exists():
        return []

    runs: list[dict] = []
    for run_dir in sorted((path for path in runs_dir.iterdir() if path.is_dir()), reverse=True):
        config = _read_json_file(run_dir / "config.json") or {}
        summary = _read_json_file(run_dir / "summary.json") or {}
        runs.append(
            {
                "run_name": run_dir.name,
                "run_dir": str(run_dir),
                "timestamp": config.get("timestamp"),
                "dataset_name": config.get("dataset_name"),
                "dataset_path": config.get("dataset_path"),
                "dataset_size": config.get("dataset_size"),
                "summary": summary,
            }
        )
    return runs


def get_run(run_name: str) -> dict:
    core_settings = load_settings()
    run_dir = Path(core_settings["runs_dir"]) / run_name
    if not run_dir.exists() or not run_dir.is_dir():
        raise Http404(f"Run '{run_name}' not found.")

    config = _read_json_file(run_dir / "config.json") or {}
    summary = _read_json_file(run_dir / "summary.json") or {}
    results_csv_path = run_dir / "benchmark_results.csv"
    return {
        "run_name": run_name,
        "run_dir": str(run_dir),
        "config": config,
        "summary": summary,
        "results_csv_path": str(results_csv_path) if results_csv_path.exists() else None,
        "summary_markdown_path": str(run_dir / "summary.md") if (run_dir / "summary.md").exists() else None,
    }


def start_run(dataset_id: str, run_label: str = "") -> dict:
    dataset = get_dataset(dataset_id)
    core_settings = load_settings()
    if run_label.strip():
        core_settings["run_label"] = run_label.strip()

    validate_settings(core_settings)
    result = execute_benchmark(core_settings, dataset_path=dataset["path"])
    return {
        "run_name": result["run_name"],
        "run_dir": str(result["run_dir"]),
        "dataset": dataset,
        "summary": result["summary"],
        "config_path": str(result["config_path"]),
        "summary_json_path": str(result["summary_json_path"]),
        "latest_csv_path": str(result["latest_csv_path"]),
        "latest_summary_path": str(result["latest_summary_path"]),
    }
