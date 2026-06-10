"""Shared ingestion and profiling schemas.

These dataclasses define the contract for the TrendGuard ingestion module.
They are intentionally framework-free so they can be reused by the backend,
training pipeline, or notebooks without importing the full ML stack.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class ColumnSpec:
    """Describes one expected CSV column."""

    name: str
    data_type: str
    required: bool = True
    allow_missing: bool = False
    allowed_values: tuple[str, ...] | None = None
    description: str = ""


@dataclass(frozen=True, slots=True)
class DatasetSpec:
    """Describes one dataset file or split."""

    name: str
    relative_path: Path
    columns: tuple[ColumnSpec, ...]
    label_column: str | None = None
    datetime_columns: tuple[str, ...] = ()
    description: str = ""


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """Represents a single schema or type validation issue."""

    row_number: int
    column_name: str
    message: str
    raw_value: str | None = None


@dataclass(frozen=True, slots=True)
class ValidationSummary:
    """High-level validation outcome for a dataset."""

    dataset_name: str
    source_path: str
    row_count: int
    missing_columns: tuple[str, ...]
    extra_columns: tuple[str, ...]
    empty_required_cells: dict[str, int]
    issues: tuple[ValidationIssue, ...]
    is_valid: bool


@dataclass(frozen=True, slots=True)
class ColumnProfile:
    """Profiling results for a single column."""

    name: str
    data_type: str
    non_null_count: int
    missing_count: int
    missing_rate: float
    unique_count: int
    top_values: tuple[tuple[str, int], ...] = ()
    numeric_summary: dict[str, float] = field(default_factory=dict)
    datetime_summary: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DatasetProfile:
    """Profiling report for one dataset."""

    dataset_name: str
    source_path: str
    row_count: int
    column_count: int
    duplicate_rows: int
    label_distribution: dict[str, int]
    columns: tuple[ColumnProfile, ...]
    sample_rows: tuple[dict[str, str], ...]
    validation: ValidationSummary


@dataclass(frozen=True, slots=True)
class IngestedDataset:
    """A loaded dataset together with validation and profiling metadata."""

    spec: DatasetSpec
    rows: tuple[dict[str, Any], ...]
    validation: ValidationSummary
    profile: DatasetProfile


@dataclass(frozen=True, slots=True)
class IngestionBundle:
    """The full output of a TrendGuard ingestion run."""

    datasets: tuple[IngestedDataset, ...]


@dataclass(frozen=True, slots=True)
class ProfileReportPaths:
    """Filesystem locations for generated profiling reports."""

    output_dir: str
    json_report: str
    markdown_report: str

