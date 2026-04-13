from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_results(csv_path: str | Path) -> pd.DataFrame:
    return pd.read_csv(csv_path)


def compute_summary(df: pd.DataFrame, max_failure_examples: int = 5) -> dict:
    summary = {
        "rows": len(df),
        "examples": int(df["example_id"].nunique()) if "example_id" in df else 0,
        "by_agent": {},
        "by_category": {},
        "evaluation_modes": {},
        "error_types": {},
        "failure_examples": {},
        "comparison": {},
    }

    for agent_type, agent_df in df.groupby("agent_type"):
        failure_count = int((agent_df["correctness"] == 0).sum())
        summary["by_agent"][agent_type] = {
            "rows": int(len(agent_df)),
            "failure_count": failure_count,
            "accuracy": round(float(agent_df["correctness"].mean()), 4),
            "success_rate": round(float(agent_df["success"].mean()), 4),
            "avg_latency_seconds": round(float(agent_df["latency_seconds"].mean()), 4),
            "avg_intermediate_steps": round(float(agent_df["intermediate_steps"].mean()), 2),
        }

        mode_counts = agent_df["evaluation_mode"].fillna("unknown").value_counts().to_dict()
        summary["evaluation_modes"][agent_type] = {str(key): int(value) for key, value in mode_counts.items()}

        error_df = agent_df[agent_df["error_type"].notna()]
        error_counts = error_df["error_type"].value_counts().to_dict() if not error_df.empty else {}
        summary["error_types"][agent_type] = {str(key): int(value) for key, value in error_counts.items()}

        failure_rows = agent_df[agent_df["correctness"] == 0][
            ["example_id", "category", "question", "predicted_answer", "judge_reasoning", "error_type"]
        ].head(max_failure_examples)
        summary["failure_examples"][agent_type] = failure_rows.fillna("").to_dict(orient="records")

    category_table = (
        df.groupby(["category", "agent_type"])["correctness"]
        .mean()
        .reset_index()
        .pivot(index="category", columns="agent_type", values="correctness")
        .fillna(0)
    )
    for category, row in category_table.iterrows():
        summary["by_category"][category] = {
            column: round(float(value), 4) for column, value in row.to_dict().items()
        }

    ordered_agents = sorted(summary["by_agent"].keys())
    if len(ordered_agents) >= 2:
        reference_agent = ordered_agents[0]
        for other_agent in ordered_agents[1:]:
            reference_metrics = summary["by_agent"][reference_agent]
            other_metrics = summary["by_agent"][other_agent]
            summary["comparison"][f"{other_agent}_vs_{reference_agent}"] = {
                "accuracy_delta": round(other_metrics["accuracy"] - reference_metrics["accuracy"], 4),
                "latency_delta_seconds": round(other_metrics["avg_latency_seconds"] - reference_metrics["avg_latency_seconds"], 4),
                "step_delta": round(other_metrics["avg_intermediate_steps"] - reference_metrics["avg_intermediate_steps"], 2),
            }

    return summary


def write_summary_markdown(summary: dict, output_path: str | Path) -> Path:
    output = Path(output_path)
    lines = [
        "# Benchmark Summary",
        "",
        f"Rows evaluated: {summary['rows']}",
        f"Unique benchmark examples: {summary['examples']}",
        "",
        "## Overall Metrics",
        "",
        "| Agent | Accuracy | Success Rate | Avg Latency (s) | Avg Steps |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]

    for agent_type, metrics in summary["by_agent"].items():
        lines.append(
            f"| {agent_type} | {metrics['accuracy']:.4f} | {metrics['success_rate']:.4f} | {metrics['avg_latency_seconds']:.4f} | {metrics['avg_intermediate_steps']:.2f} |"
        )

    lines.extend([
        "",
        "## Accuracy by Category",
        "",
    ])

    category_agents = set()
    for metrics in summary["by_category"].values():
        category_agents.update(metrics.keys())
    ordered_agents = sorted(category_agents)
    if ordered_agents:
        header = "| Category | " + " | ".join(ordered_agents) + " |"
        separator = "| --- | " + " | ".join(["---:"] * len(ordered_agents)) + " |"
        lines.extend([header, separator])

        for category, metrics in summary["by_category"].items():
            values = " | ".join(f"{metrics.get(agent, 0):.4f}" for agent in ordered_agents)
            lines.append(f"| {category} | {values} |")

    lines.extend([
        "",
        "## Evaluation Modes",
        "",
    ])

    for agent_type, mode_counts in summary["evaluation_modes"].items():
        lines.append(f"### {agent_type}")
        lines.append("")
        if not mode_counts:
            lines.append("No evaluation modes recorded.")
        else:
            lines.append("| Evaluation Mode | Count |")
            lines.append("| --- | ---: |")
            for mode, count in mode_counts.items():
                lines.append(f"| {mode} | {count} |")
        lines.append("")

    lines.extend([
        "## Error Type Breakdown",
        "",
    ])

    for agent_type, error_counts in summary["error_types"].items():
        lines.append(f"### {agent_type}")
        lines.append("")
        if not error_counts:
            lines.append("No execution or runtime errors recorded.")
        else:
            lines.append("| Error Type | Count |")
            lines.append("| --- | ---: |")
            for error_type, count in error_counts.items():
                lines.append(f"| {error_type} | {count} |")
        lines.append("")

    if summary["comparison"]:
        lines.extend([
            "## Agent Comparison",
            "",
            "| Comparison | Accuracy Delta | Latency Delta (s) | Step Delta |",
            "| --- | ---: | ---: | ---: |",
        ])
        for comparison_name, metrics in summary["comparison"].items():
            lines.append(
                f"| {comparison_name} | {metrics['accuracy_delta']:.4f} | {metrics['latency_delta_seconds']:.4f} | {metrics['step_delta']:.2f} |"
            )
        lines.append("")

    lines.extend([
        "## Failure Examples",
        "",
    ])

    for agent_type, failures in summary["failure_examples"].items():
        lines.append(f"### {agent_type}")
        lines.append("")
        if not failures:
            lines.append("No failed examples recorded.")
            lines.append("")
            continue
        lines.append("| Example ID | Category | Error Type | Question | Judge Reasoning |")
        lines.append("| --- | --- | --- | --- | --- |")
        for failure in failures:
            question = str(failure.get("question", "")).replace("|", "/")
            reasoning = str(failure.get("judge_reasoning", "")).replace("|", "/")
            lines.append(
                f"| {failure.get('example_id', '')} | {failure.get('category', '')} | {failure.get('error_type', '')} | {question} | {reasoning} |"
            )
        lines.append("")

    output.write_text("\n".join(lines), encoding="utf-8")
    return output


def print_summary(summary: dict) -> None:
    for agent_type, metrics in summary["by_agent"].items():
        print(
            f"{agent_type}: accuracy={metrics['accuracy']:.4f}, success_rate={metrics['success_rate']:.4f}, avg_latency_seconds={metrics['avg_latency_seconds']:.4f}, avg_steps={metrics['avg_intermediate_steps']:.2f}"
        )
