"""Report generation helpers for TrendGuard ingestion profiling."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from .schemas import IngestionBundle, ProfileReportPaths


def _to_jsonable(value: Any) -> Any:
    """Convert dataclasses, paths, and containers into JSON-safe objects."""

    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return {key: _to_jsonable(inner) for key, inner in asdict(value).items()}
    if isinstance(value, dict):
        return {key: _to_jsonable(inner) for key, inner in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(inner) for inner in value]
    return value


def _bundle_to_json(bundle: IngestionBundle) -> dict:
    """Convert the ingestion bundle into a JSON-friendly dictionary."""

    return _to_jsonable(bundle)


def _render_dataset_markdown(dataset: dict) -> str:
    """Render one dataset profile into Markdown."""

    lines: list[str] = []
    lines.append(f"## {dataset['spec']['name']}")
    lines.append("")
    lines.append(f"- Source: `{dataset['spec']['relative_path']}`")
    lines.append(f"- Rows: `{dataset['profile']['row_count']}`")
    lines.append(f"- Columns: `{dataset['profile']['column_count']}`")
    lines.append(f"- Duplicate rows: `{dataset['profile']['duplicate_rows']}`")
    lines.append(f"- Valid schema: `{dataset['validation']['is_valid']}`")
    lines.append("")

    lines.append("### Label distribution")
    if dataset["profile"]["label_distribution"]:
        for label, count in dataset["profile"]["label_distribution"].items():
            lines.append(f"- `{label}`: `{count}`")
    else:
        lines.append("- Not available")
    lines.append("")

    lines.append("### Validation summary")
    if dataset["validation"]["missing_columns"]:
        lines.append(f"- Missing columns: {', '.join(dataset['validation']['missing_columns'])}")
    else:
        lines.append("- Missing columns: none")
    if dataset["validation"]["extra_columns"]:
        lines.append(f"- Extra columns: {', '.join(dataset['validation']['extra_columns'])}")
    else:
        lines.append("- Extra columns: none")
    if dataset["validation"]["issues"]:
        lines.append(f"- Issues: `{len(dataset['validation']['issues'])}`")
    else:
        lines.append("- Issues: none")
    lines.append("")

    lines.append("### Column profile")
    lines.append("| Column | Type | Missing | Missing Rate | Unique | Top Values |")
    lines.append("| --- | --- | ---: | ---: | ---: | --- |")
    for column in dataset["profile"]["columns"]:
        top_values = ", ".join(f"{key} ({value})" for key, value in column["top_values"][:3]) or "-"
        lines.append(
            f"| {column['name']} | {column['data_type']} | {column['missing_count']} | "
            f"{column['missing_rate']:.4f} | {column['unique_count']} | {top_values} |"
        )
    lines.append("")

    lines.append("### Sample rows")
    if dataset["profile"]["sample_rows"]:
        for index, row in enumerate(dataset["profile"]["sample_rows"], start=1):
            lines.append(f"- Sample {index}: `{row}`")
    else:
        lines.append("- No sample rows available")
    lines.append("")
    return "\n".join(lines)


def write_profile_reports(bundle: IngestionBundle, output_dir: Path) -> ProfileReportPaths:
    """Write JSON and Markdown profiling reports to disk."""

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "data_ingestion_profile.json"
    markdown_path = output_dir / "data_ingestion_profile.md"

    payload = _bundle_to_json(bundle)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    markdown_lines = ["# TrendGuard Data Ingestion Profile", ""]
    markdown_lines.append(
        "This report summarizes dataset loading, schema validation, missing-value detection, "
        "and profiling results for both TrendGuard source datasets."
    )
    markdown_lines.append("")
    for dataset in payload["datasets"]:
        markdown_lines.append(_render_dataset_markdown(dataset))
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")

    return ProfileReportPaths(
        output_dir=str(output_dir),
        json_report=str(json_path),
        markdown_report=str(markdown_path),
    )
