"""TrendGuard data ingestion, validation, and profiling.

The ingestion layer is intentionally implemented with the Python standard
library so it can run in lightweight environments without requiring pandas.
It loads both source datasets, validates their declared schemas, detects
missing values, and builds a profiling report for downstream analysis.
"""

from __future__ import annotations

import csv
import logging
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import mean, median
from typing import Any

from .exceptions import DataIngestionError, DatasetNotFoundError, ProfilingError, SchemaValidationError
from .reporting import write_profile_reports
from .schemas import (
    ColumnProfile,
    ColumnSpec,
    DatasetProfile,
    DatasetSpec,
    IngestedDataset,
    IngestionBundle,
    ProfileReportPaths,
    ValidationIssue,
    ValidationSummary,
)


@dataclass(slots=True)
class _ColumnAccumulator:
    """Internal state used while profiling a single column."""

    spec: ColumnSpec
    non_null_count: int = 0
    missing_count: int = 0
    distinct_values: set[str] = None  # type: ignore[assignment]
    counter: Counter[str] = None  # type: ignore[assignment]
    numeric_values: list[float] = None  # type: ignore[assignment]
    datetime_values: list[datetime] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.distinct_values = set()
        self.counter = Counter()
        self.numeric_values = []
        self.datetime_values = []

    def observe(self, raw_value: Any, is_missing: bool, parsed_value: Any | None) -> None:
        if is_missing:
            self.missing_count += 1
            return

        self.non_null_count += 1
        value_text = str(raw_value)
        self.distinct_values.add(value_text)
        self.counter[value_text] += 1

        if self.spec.data_type in {"int", "float"} and isinstance(parsed_value, (int, float)):
            self.numeric_values.append(float(parsed_value))
        elif self.spec.data_type == "datetime" and isinstance(parsed_value, datetime):
            self.datetime_values.append(parsed_value)

    def build(self, total_rows: int) -> ColumnProfile:
        missing_rate = self.missing_count / total_rows if total_rows else 0.0
        top_values = tuple(self.counter.most_common(5))

        numeric_summary: dict[str, float] = {}
        if self.numeric_values:
            numeric_summary = {
                "min": float(min(self.numeric_values)),
                "max": float(max(self.numeric_values)),
                "mean": float(mean(self.numeric_values)),
                "median": float(median(self.numeric_values)),
            }

        datetime_summary: dict[str, str] = {}
        if self.datetime_values:
            datetime_summary = {
                "min": min(self.datetime_values).isoformat(),
                "max": max(self.datetime_values).isoformat(),
            }

        return ColumnProfile(
            name=self.spec.name,
            data_type=self.spec.data_type,
            non_null_count=self.non_null_count,
            missing_count=self.missing_count,
            missing_rate=missing_rate,
            unique_count=len(self.distinct_values),
            top_values=top_values,
            numeric_summary=numeric_summary,
            datetime_summary=datetime_summary,
        )


class TrendGuardDataIngestor:
    """Load, validate, and profile the TrendGuard datasets."""

    _MISSING_TOKENS = frozenset({"", "na", "n/a", "null", "none", "nan"})
    _BOOLEAN_TRUE = frozenset({"true", "1", "yes", "y", "t"})
    _BOOLEAN_FALSE = frozenset({"false", "0", "no", "n", "f"})
    _DATETIME_FORMATS = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
    )

    def __init__(
        self,
        base_data_dir: str | Path | None = None,
        *,
        logger: logging.Logger | None = None,
        max_validation_issues: int = 100,
        sample_row_limit: int = 5,
    ) -> None:
        self.logger = logger or logging.getLogger(__name__)
        self.max_validation_issues = max_validation_issues
        self.sample_row_limit = sample_row_limit
        self.project_root = Path(__file__).resolve().parents[3]
        self.base_data_dir = Path(base_data_dir) if base_data_dir is not None else self.project_root / "data"
        self.dataset_specs = self._build_dataset_specs()

    def load_all(self, *, strict_validation: bool = True) -> IngestionBundle:
        """Load all configured datasets into memory."""

        datasets: list[IngestedDataset] = []
        for spec in self.dataset_specs:
            self.logger.info("Loading dataset: %s", spec.name)
            dataset = self.load_dataset(spec, strict_validation=strict_validation)
            datasets.append(dataset)
        return IngestionBundle(datasets=tuple(datasets))

    def load_dataset(self, spec: DatasetSpec, *, strict_validation: bool = True) -> IngestedDataset:
        """Load one dataset, validate it, and create its profile."""

        path = self.base_data_dir / spec.relative_path
        if not path.exists():
            raise DatasetNotFoundError(f"Dataset not found: {path}")

        rows, headers = self._read_csv(path)
        validation = self.validate_schema(spec, path, rows, headers)
        if strict_validation and not validation.is_valid:
            raise SchemaValidationError(self._format_validation_error(validation))

        profile = self.profile_dataset(spec, path, rows, validation)
        return IngestedDataset(spec=spec, rows=tuple(rows), validation=validation, profile=profile)

    def generate_profiling_report(
        self,
        bundle: IngestionBundle,
        *,
        output_dir: str | Path | None = None,
    ) -> ProfileReportPaths:
        """Write JSON and Markdown profiling reports for a loaded bundle."""

        report_dir = (
            Path(output_dir)
            if output_dir is not None
            else self.project_root / "ml" / "artifacts" / "data_ingestion_reports"
        )
        try:
            return write_profile_reports(bundle, report_dir)
        except OSError as exc:  # pragma: no cover - filesystem failures are environment-specific
            raise ProfilingError(f"Failed to write profiling report: {exc}") from exc

    def validate_schema(
        self,
        spec: DatasetSpec,
        source_path: Path,
        rows: list[dict[str, str]],
        headers: list[str],
    ) -> ValidationSummary:
        """Validate headers, missing cells, and basic type constraints."""

        expected_columns = [column.name for column in spec.columns]
        expected_lookup = {column.name: column for column in spec.columns}
        missing_columns = tuple(column for column in expected_columns if column not in headers)
        extra_columns = tuple(column for column in headers if column not in expected_lookup)

        issues: list[ValidationIssue] = []
        empty_required_cells: dict[str, int] = defaultdict(int)

        for row_index, row in enumerate(rows, start=2):
            for column in spec.columns:
                raw_value = row.get(column.name)
                if self._is_missing(raw_value):
                    if column.required and not column.allow_missing:
                        empty_required_cells[column.name] += 1
                        if len(issues) < self.max_validation_issues:
                            issues.append(
                                ValidationIssue(
                                    row_number=row_index,
                                    column_name=column.name,
                                    message="Missing required value",
                                    raw_value=raw_value,
                                )
                            )
                    continue

                try:
                    parsed_value = self._parse_value(raw_value, column.data_type)
                except ValueError as exc:
                    if len(issues) < self.max_validation_issues:
                        issues.append(
                            ValidationIssue(
                                row_number=row_index,
                                column_name=column.name,
                                message=str(exc),
                                raw_value=raw_value,
                            )
                        )
                    continue

                if column.allowed_values is not None and str(raw_value) not in column.allowed_values:
                    if len(issues) < self.max_validation_issues:
                        allowed = ", ".join(column.allowed_values)
                        issues.append(
                            ValidationIssue(
                                row_number=row_index,
                                column_name=column.name,
                                message=f"Value {raw_value!r} is outside the allowed set: {allowed}",
                                raw_value=raw_value,
                            )
                        )

                if spec.label_column and column.name == spec.label_column and parsed_value is None:
                    if len(issues) < self.max_validation_issues:
                        issues.append(
                            ValidationIssue(
                                row_number=row_index,
                                column_name=column.name,
                                message="Label column could not be parsed",
                                raw_value=raw_value,
                            )
                        )

        is_valid = not missing_columns and not issues
        return ValidationSummary(
            dataset_name=spec.name,
            source_path=str(source_path),
            row_count=len(rows),
            missing_columns=missing_columns,
            extra_columns=extra_columns,
            empty_required_cells=dict(empty_required_cells),
            issues=tuple(issues),
            is_valid=is_valid,
        )

    def profile_dataset(
        self,
        spec: DatasetSpec,
        source_path: Path,
        rows: list[dict[str, str]],
        validation: ValidationSummary,
    ) -> DatasetProfile:
        """Profile one dataset using the same schema definitions as validation."""

        try:
            accumulators = {column.name: _ColumnAccumulator(column) for column in spec.columns}
            duplicate_counter: Counter[tuple[str, ...]] = Counter()
            sample_rows: list[dict[str, str]] = []
            label_distribution: Counter[str] = Counter()

            for row in rows:
                if len(sample_rows) < self.sample_row_limit:
                    sample_rows.append(dict(row))

                fingerprint = tuple(str(row.get(column.name, "")) for column in spec.columns)
                duplicate_counter[fingerprint] += 1

                for column in spec.columns:
                    raw_value = row.get(column.name)
                    is_missing = self._is_missing(raw_value)
                    parsed_value = None
                    if not is_missing:
                        try:
                            parsed_value = self._parse_value(raw_value, column.data_type)
                        except ValueError:
                            parsed_value = None
                    accumulators[column.name].observe(raw_value, is_missing, parsed_value)

                    if spec.label_column and column.name == spec.label_column and not is_missing:
                        label_distribution[str(raw_value)] += 1

            profiles = tuple(accumulator.build(len(rows)) for accumulator in accumulators.values())
            duplicate_rows = sum(count - 1 for count in duplicate_counter.values() if count > 1)

            return DatasetProfile(
                dataset_name=spec.name,
                source_path=str(source_path),
                row_count=len(rows),
                column_count=len(spec.columns),
                duplicate_rows=duplicate_rows,
                label_distribution=dict(label_distribution),
                columns=profiles,
                sample_rows=tuple(sample_rows),
                validation=validation,
            )
        except Exception as exc:  # pragma: no cover - defensive guard for unexpected parsing failures
            raise ProfilingError(f"Failed to profile dataset {spec.name}: {exc}") from exc

    def _build_dataset_specs(self) -> tuple[DatasetSpec, ...]:
        """Define the canonical TrendGuard dataset contracts."""

        deep_fake_text_columns = (
            ColumnSpec("user_id", "str", description="User identifier, stored as text because source IDs may be prefixed."),
            ColumnSpec("status_id", "str", description="Tweet/status identifier, stored as text because source IDs may be prefixed."),
            ColumnSpec("screen_name", "str", description="User or account display handle."),
            ColumnSpec("account.type", "str", description="Observed account type."),
            ColumnSpec("class_type", "str", description="Reference label used by the dataset."),
        )

        bot_detection_columns = (
            ColumnSpec("User ID", "int", description="Unique user identifier."),
            ColumnSpec("Username", "str", description="Account username."),
            ColumnSpec("Tweet", "str", description="Tweet text."),
            ColumnSpec("Retweet Count", "int", description="Retweet count."),
            ColumnSpec("Mention Count", "int", description="Mention count."),
            ColumnSpec("Follower Count", "int", description="Follower count."),
            ColumnSpec("Verified", "bool", description="Whether the account is verified."),
            ColumnSpec("Bot Label", "int", description="Binary bot label."),
            ColumnSpec("Location", "str", description="Account location."),
            ColumnSpec("Created At", "datetime", description="Tweet creation timestamp."),
            ColumnSpec("Hashtags", "str", required=False, allow_missing=True, description="Hashtags associated with the tweet."),
        )

        return (
            DatasetSpec(
                name="twitter_deep_fake_text_train",
                relative_path=Path("data1/train.csv"),
                columns=deep_fake_text_columns,
                label_column="class_type",
                description="Training split of the Twitter deep fake text dataset.",
            ),
            DatasetSpec(
                name="twitter_deep_fake_text_validation",
                relative_path=Path("data1/validation.csv"),
                columns=deep_fake_text_columns,
                label_column="class_type",
                description="Validation split of the Twitter deep fake text dataset.",
            ),
            DatasetSpec(
                name="twitter_deep_fake_text_test",
                relative_path=Path("data1/test.csv"),
                columns=deep_fake_text_columns,
                label_column="class_type",
                description="Test split of the Twitter deep fake text dataset.",
            ),
            DatasetSpec(
                name="twitter_bot_detection",
                relative_path=Path("data2/bot_detection_data.csv"),
                columns=bot_detection_columns,
                label_column="Bot Label",
                datetime_columns=("Created At",),
                description="Twitter bot detection dataset used to enrich behavioral graph features.",
            ),
        )

    def _read_csv(self, path: Path) -> tuple[list[dict[str, str]], list[str]]:
        """Read a CSV file and normalize header names."""

        self.logger.debug("Reading CSV file: %s", path)
        try:
            with path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                if reader.fieldnames is None:
                    raise DataIngestionError(f"CSV file has no header row: {path}")

                headers = [header.strip() for header in reader.fieldnames]
                rows: list[dict[str, str]] = []
                for raw_row in reader:
                    row: dict[str, str] = {}
                    for key, value in raw_row.items():
                        normalized_key = key.strip() if key is not None else ""
                        row[normalized_key] = "" if value is None else str(value).strip()
                    rows.append(row)
                return rows, headers
        except OSError as exc:
            raise DatasetNotFoundError(f"Unable to read dataset file {path}: {exc}") from exc

    def _is_missing(self, raw_value: Any) -> bool:
        """Return True when a cell should be considered missing."""

        if raw_value is None:
            return True
        value = str(raw_value).strip().lower()
        return value in self._MISSING_TOKENS

    def _parse_value(self, raw_value: Any, data_type: str) -> Any:
        """Convert a raw CSV string into a typed Python value."""

        text = str(raw_value).strip()
        if data_type == "str":
            return text
        if data_type == "int":
            if text == "":
                raise ValueError("Expected integer but received an empty value")
            return int(text)
        if data_type == "float":
            if text == "":
                raise ValueError("Expected float but received an empty value")
            return float(text)
        if data_type == "bool":
            lowered = text.lower()
            if lowered in self._BOOLEAN_TRUE:
                return True
            if lowered in self._BOOLEAN_FALSE:
                return False
            raise ValueError(f"Expected boolean value, received {raw_value!r}")
        if data_type == "datetime":
            return self._parse_datetime(text)
        raise ValueError(f"Unsupported data type declared in schema: {data_type}")

    def _parse_datetime(self, text: str) -> datetime:
        """Parse a timestamp with a small set of conservative formats."""

        normalized = text.replace("Z", "+00:00")
        for fmt in self._DATETIME_FORMATS:
            try:
                return datetime.strptime(normalized, fmt)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(normalized)
        except ValueError as exc:
            raise ValueError(f"Expected datetime value, received {text!r}") from exc

    def _format_validation_error(self, validation: ValidationSummary) -> str:
        """Render a readable validation failure message."""

        lines = [f"Validation failed for {validation.dataset_name}"]
        if validation.missing_columns:
            lines.append(f"Missing columns: {', '.join(validation.missing_columns)}")
        if validation.extra_columns:
            lines.append(f"Extra columns: {', '.join(validation.extra_columns)}")
        if validation.empty_required_cells:
            empty_summary = ", ".join(f"{column}={count}" for column, count in validation.empty_required_cells.items())
            lines.append(f"Empty required cells: {empty_summary}")
        if validation.issues:
            lines.append(f"First issues: {validation.issues[0].column_name} -> {validation.issues[0].message}")
        return " | ".join(lines)
