from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.schemas import BenchmarkExample

REQUIRED_EXAMPLE_FIELDS = ("id", "question", "expected_answer", "category")
OPTIONAL_EXAMPLE_FIELDS = ("difficulty", "expected_sql", "expected_result")


class DatasetValidationError(ValueError):
    pass


def _ensure_non_empty_string(value: Any, field_name: str, context: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DatasetValidationError(f"{context} field '{field_name}' must be a non-empty string.")
    return value.strip()


def _normalize_optional_string(value: Any, field_name: str, context: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise DatasetValidationError(f"{context} field '{field_name}' must be a string when provided.")
    normalized = value.strip()
    return normalized or None


def _resolve_optional_path(base_dir: Path, raw_path: Any) -> Path | None:
    if raw_path is None:
        return None
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise DatasetValidationError("Dataset database field 'path' must be a non-empty string when provided.")

    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = (base_dir / candidate).resolve()
    else:
        candidate = candidate.resolve()
    return candidate


def _extract_examples_payload(payload: Any, dataset_path: Path) -> tuple[list[Any], dict]:
    metadata = {
        "dataset_path": dataset_path.resolve(),
        "dataset_name": dataset_path.stem,
        "dataset_description": None,
        "database_path": None,
        "database_url": None,
    }

    if isinstance(payload, list):
        return payload, metadata

    if not isinstance(payload, dict):
        raise DatasetValidationError(
            "Dataset JSON must be either a list of examples or an object with an 'examples' array."
        )

    examples = payload.get("examples")
    if not isinstance(examples, list):
        raise DatasetValidationError("Dataset object must contain an 'examples' array.")

    metadata["dataset_name"] = _normalize_optional_string(payload.get("name"), "name", "Dataset") or dataset_path.stem
    metadata["dataset_description"] = _normalize_optional_string(
        payload.get("description"),
        "description",
        "Dataset",
    )

    database_payload = payload.get("database")
    if database_payload is not None:
        if not isinstance(database_payload, dict):
            raise DatasetValidationError("Dataset field 'database' must be an object when provided.")
        metadata["database_path"] = _resolve_optional_path(dataset_path.parent, database_payload.get("path"))
        metadata["database_url"] = _normalize_optional_string(
            database_payload.get("url"),
            "url",
            "Dataset database",
        )

    return examples, metadata


def validate_dataset_examples(examples_payload: list[Any]) -> list[BenchmarkExample]:
    if not examples_payload:
        raise DatasetValidationError("Dataset must contain at least one example.")

    validated_examples: list[BenchmarkExample] = []
    seen_ids: set[str] = set()

    for index, item in enumerate(examples_payload):
        context = f"Dataset example at index {index}"
        if not isinstance(item, dict):
            raise DatasetValidationError(f"{context} must be an object.")

        example_data = {
            field_name: _ensure_non_empty_string(item.get(field_name), field_name, context)
            for field_name in REQUIRED_EXAMPLE_FIELDS
        }

        for field_name in OPTIONAL_EXAMPLE_FIELDS:
            example_data[field_name] = _normalize_optional_string(item.get(field_name), field_name, context)

        example_id = example_data["id"]
        if example_id in seen_ids:
            raise DatasetValidationError(f"Dataset example id '{example_id}' is duplicated.")
        seen_ids.add(example_id)

        validated_examples.append(BenchmarkExample(**example_data))

    return validated_examples


def load_dataset_bundle(dataset_path: str | Path) -> dict:
    path = Path(dataset_path)

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DatasetValidationError(f"Dataset file '{path}' is not valid JSON: {exc}") from exc

    examples_payload, metadata = _extract_examples_payload(payload, path)
    examples = validate_dataset_examples(examples_payload)

    categories = sorted({example.category for example in examples})
    metadata.update(
        {
            "examples": examples,
            "example_count": len(examples),
            "categories": categories,
        }
    )
    return metadata


def resolve_dataset_database_settings(dataset_bundle: dict, fallback_db_path: str | Path, fallback_db_url: str | None) -> tuple[Path, str | None]:
    database_path = dataset_bundle.get("database_path") or Path(fallback_db_path)
    database_url = dataset_bundle.get("database_url") or fallback_db_url
    return Path(database_path), database_url
