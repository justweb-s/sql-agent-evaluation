from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.agents import build_structured_agent, run_baseline_agent, run_structured_agent
from src.config import load_settings, validate_settings
from src.datasets import load_dataset_bundle, resolve_dataset_database_settings
from src.db import prepare_database
from src.evaluators import build_judge_llm, safe_evaluate_answer
from src.report import compute_summary, print_summary, write_summary_markdown
from src.schemas import BenchmarkExample, BenchmarkRow


def classify_error(result) -> str | None:
    if result.success and not result.error:
        return None
    error_text = (result.error or "").lower()
    if not error_text:
        return "unknown_error"
    if "no such table" in error_text or "unknown column" in error_text or "no such column" in error_text:
        return "schema_error"
    if "syntax" in error_text or "sqlite" in error_text or "sql" in error_text:
        return "sql_execution_error"
    if "rate limit" in error_text or "timeout" in error_text:
        return "runtime_error"
    return "other_error"


def normalize_text(value: str | None) -> str:
    return " ".join((value or "").strip().lower().split())


def evaluate_result(example: BenchmarkExample, result, settings: dict, judge_llm=None):
    if example.expected_result is not None:
        predicted = normalize_text(result.raw_result)
        expected = normalize_text(example.expected_result)
        score = int(predicted == expected and bool(predicted))
        reason = "Exact raw result match." if score else "Raw result does not match expected_result."
        return "expected_result", score, reason

    evaluation = safe_evaluate_answer(
        question=example.question,
        expected_answer=example.expected_answer,
        predicted_answer=result.final_answer,
        judge_model_name=settings["judge_model_name"],
        judge_llm=judge_llm,
    )
    return "llm_judge", evaluation.correctness, evaluation.judge_reasoning


def run_single_example(example: BenchmarkExample, db, settings: dict, judge_llm=None, compiled_structured_agent=None) -> list[BenchmarkRow]:
    baseline_result = run_baseline_agent(
        question=example.question,
        db=db,
        model_name=settings["model_name"],
        top_k=settings["top_k"],
    )
    structured_result = run_structured_agent(
        question=example.question,
        db=db,
        model_name=settings["model_name"],
        top_k=settings["top_k"],
        compiled_agent=compiled_structured_agent,
    )

    rows: list[BenchmarkRow] = []
    for result in [baseline_result, structured_result]:
        evaluation_mode, correctness, judge_reasoning = evaluate_result(
            example=example,
            result=result,
            settings=settings,
            judge_llm=judge_llm,
        )
        rows.append(
            BenchmarkRow(
                example_id=example.id,
                category=example.category,
                difficulty=example.difficulty,
                agent_type=result.agent_type,
                question=example.question,
                expected_answer=example.expected_answer,
                expected_sql=example.expected_sql,
                expected_result=example.expected_result,
                predicted_answer=result.final_answer,
                evaluation_mode=evaluation_mode,
                correctness=correctness,
                judge_reasoning=judge_reasoning,
                success=result.success,
                latency_seconds=result.latency_seconds,
                sql_query=result.sql_query,
                raw_result=result.raw_result,
                intermediate_steps=result.intermediate_steps,
                error_type=classify_error(result),
                error=result.error,
            )
        )
    return rows


def prepare_benchmark_resources(dataset_path: str | Path, settings: dict) -> dict:
    dataset_bundle = load_dataset_bundle(dataset_path)
    database_path, database_url = resolve_dataset_database_settings(
        dataset_bundle=dataset_bundle,
        fallback_db_path=settings["chinook_db_path"],
        fallback_db_url=settings["chinook_db_url"],
    )
    db = prepare_database(database_path, database_url)
    judge_llm = build_judge_llm(settings["judge_model_name"])
    compiled_structured_agent = build_structured_agent(
        db=db,
        model_name=settings["model_name"],
        top_k=settings["top_k"],
    )
    return {
        "dataset_bundle": dataset_bundle,
        "database_path": database_path,
        "database_url": database_url,
        "db": db,
        "judge_llm": judge_llm,
        "compiled_structured_agent": compiled_structured_agent,
    }


def run_benchmark(dataset_path: str | Path, settings: dict) -> tuple[list[BenchmarkRow], dict, dict]:
    resources = prepare_benchmark_resources(dataset_path, settings)
    examples = resources["dataset_bundle"]["examples"]

    rows: list[BenchmarkRow] = []
    for example in examples:
        rows.extend(
            run_single_example(
                example=example,
                db=resources["db"],
                settings=settings,
                judge_llm=resources["judge_llm"],
                compiled_structured_agent=resources["compiled_structured_agent"],
            )
        )
    return rows, resources["dataset_bundle"], resources


def create_run_context(settings: dict) -> dict:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_name = f"{settings['run_label']}_{timestamp}"
    run_dir = Path(settings["runs_dir"]) / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    return {
        "run_name": run_name,
        "timestamp": timestamp,
        "run_dir": run_dir,
    }


def save_results(rows: list[BenchmarkRow], output_dir: str | Path, filename: str = "benchmark_results.csv") -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / filename
    df = pd.DataFrame([asdict(row) for row in rows])
    df.to_csv(csv_path, index=False)
    return csv_path


def save_run_config(settings: dict, run_context: dict, dataset_bundle: dict, resources: dict) -> Path:
    config_snapshot = {
        "run_name": run_context["run_name"],
        "timestamp": run_context["timestamp"],
        "model_name": settings["model_name"],
        "judge_model_name": settings["judge_model_name"],
        "dataset_name": dataset_bundle["dataset_name"],
        "dataset_path": str(dataset_bundle["dataset_path"]),
        "dataset_description": dataset_bundle["dataset_description"],
        "dataset_size": dataset_bundle["example_count"],
        "dataset_categories": dataset_bundle["categories"],
        "database_path": str(resources["database_path"]),
        "database_url": resources["database_url"],
        "top_k": settings["top_k"],
        "langchain_project": settings["langchain_project"],
        "max_failure_examples": settings["max_failure_examples"],
    }
    output_path = Path(run_context["run_dir"]) / "config.json"
    output_path.write_text(json.dumps(config_snapshot, indent=2), encoding="utf-8")
    return output_path


def save_summary_json(summary: dict, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return path


def execute_benchmark(settings: dict, dataset_path: str | Path | None = None) -> dict:
    run_context = create_run_context(settings)
    target_dataset_path = dataset_path or settings["dataset_path"]

    rows, dataset_bundle, resources = run_benchmark(target_dataset_path, settings)
    save_results(rows, run_context["run_dir"])

    df = pd.DataFrame([asdict(row) for row in rows])
    summary = compute_summary(df, max_failure_examples=settings["max_failure_examples"])
    config_path = save_run_config(settings, run_context, dataset_bundle=dataset_bundle, resources=resources)
    summary_json_path = save_summary_json(summary, Path(run_context["run_dir"]) / "summary.json")
    write_summary_markdown(summary, Path(run_context["run_dir"]) / "summary.md")
    latest_csv_path = save_results(rows, settings["results_dir"], filename=f"benchmark_results_{run_context['timestamp']}.csv")
    latest_summary_path = write_summary_markdown(summary, Path(settings["results_dir"]) / "summary.md")

    return {
        "run_name": run_context["run_name"],
        "run_dir": run_context["run_dir"],
        "rows": rows,
        "summary": summary,
        "dataset_bundle": dataset_bundle,
        "resources": resources,
        "config_path": config_path,
        "summary_json_path": summary_json_path,
        "latest_csv_path": latest_csv_path,
        "latest_summary_path": latest_summary_path,
    }


def main() -> None:
    settings = load_settings()
    validate_settings(settings)
    result = execute_benchmark(settings)

    print(f"Saved detailed results to: {result['latest_csv_path']}")
    print(f"Saved summary to: {result['latest_summary_path']}")
    print(f"Saved run artifacts to: {result['run_dir']}")
    print(
        f"Loaded dataset: {result['dataset_bundle']['dataset_name']} ({result['dataset_bundle']['example_count']} examples)"
    )
    print(f"Saved run config to: {result['config_path']}")
    print(f"Saved run summary JSON to: {result['summary_json_path']}")
    print_summary(result["summary"])


if __name__ == "__main__":
    main()
