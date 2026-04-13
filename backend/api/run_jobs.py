from __future__ import annotations

import json
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Thread

from django.conf import settings as django_settings
from django.http import Http404

from api.services import get_dataset
from src.benchmark import execute_benchmark
from src.config import load_settings, validate_settings

_RUN_JOB_THREADS: dict[str, Thread] = {}
_ACTIVE_JOB_STATUSES = {"queued", "running"}


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _jobs_dir() -> Path:
    jobs_dir = Path(django_settings.BENCHMARK_RUN_JOBS_DIR)
    jobs_dir.mkdir(parents=True, exist_ok=True)
    return jobs_dir


def _job_path(job_id: str) -> Path:
    return _jobs_dir() / f"{job_id}.json"


def _write_job_payload(job_id: str, payload: dict) -> dict:
    path = _job_path(job_id)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temp_path.replace(path)
    return payload


def _read_job_payload(job_id: str) -> dict:
    path = _job_path(job_id)
    if not path.exists():
        raise Http404(f"Run job '{job_id}' not found.")
    return json.loads(path.read_text(encoding="utf-8"))


def _update_job_payload(job_id: str, **changes) -> dict:
    payload = _read_job_payload(job_id)
    payload.update(changes)
    payload["updated_at"] = _utc_timestamp()
    return _write_job_payload(job_id, payload)


def list_run_jobs(active_only: bool = False) -> list[dict]:
    jobs: list[dict] = []
    for job_path in sorted(_jobs_dir().glob("*.json"), reverse=True):
        payload = json.loads(job_path.read_text(encoding="utf-8"))
        if active_only and payload.get("status") not in _ACTIVE_JOB_STATUSES:
            continue
        jobs.append(payload)

    return sorted(
        jobs,
        key=lambda item: item.get("updated_at") or item.get("created_at") or "",
        reverse=True,
    )


def get_run_job(job_id: str) -> dict:
    return _read_job_payload(job_id)


def _run_job_worker(job_id: str, dataset: dict, run_label: str) -> None:
    _update_job_payload(job_id, status="running", started_at=_utc_timestamp(), error=None, error_type=None)

    try:
        core_settings = load_settings()
        if run_label.strip():
            core_settings["run_label"] = run_label.strip()

        validate_settings(core_settings)
        result = execute_benchmark(core_settings, dataset_path=dataset["path"])
        _update_job_payload(
            job_id,
            status="succeeded",
            finished_at=_utc_timestamp(),
            run_name=result["run_name"],
            run_dir=str(result["run_dir"]),
            summary=result["summary"],
            config_path=str(result["config_path"]),
            summary_json_path=str(result["summary_json_path"]),
            latest_csv_path=str(result["latest_csv_path"]),
            latest_summary_path=str(result["latest_summary_path"]),
        )
    except Exception as exc:
        _update_job_payload(
            job_id,
            status="failed",
            finished_at=_utc_timestamp(),
            error=str(exc),
            error_type=exc.__class__.__name__,
            traceback=traceback.format_exc(),
        )
    finally:
        _RUN_JOB_THREADS.pop(job_id, None)


def start_run_job(dataset_id: str, run_label: str = "") -> dict:
    dataset = get_dataset(dataset_id)
    job_id = uuid.uuid4().hex[:12]
    now = _utc_timestamp()
    payload = {
        "job_id": job_id,
        "status": "queued",
        "mode": "async",
        "created_at": now,
        "updated_at": now,
        "started_at": None,
        "finished_at": None,
        "dataset": dataset,
        "run_label": run_label.strip(),
        "run_name": None,
        "run_dir": None,
        "summary": None,
        "config_path": None,
        "summary_json_path": None,
        "latest_csv_path": None,
        "latest_summary_path": None,
        "error": None,
        "error_type": None,
        "traceback": None,
    }
    _write_job_payload(job_id, payload)

    worker = Thread(target=_run_job_worker, args=(job_id, dataset, run_label), daemon=True)
    _RUN_JOB_THREADS[job_id] = worker
    worker.start()
    return payload
