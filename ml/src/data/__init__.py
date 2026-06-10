"""Data ingestion and profiling utilities for TrendGuard."""

from .exceptions import DataIngestionError, DatasetNotFoundError, SchemaValidationError
from .ingestion import TrendGuardDataIngestor
from .schemas import (
    ColumnProfile,
    ColumnSpec,
    DatasetProfile,
    DatasetSpec,
    IngestionBundle,
    IngestedDataset,
    ProfileReportPaths,
    ValidationIssue,
    ValidationSummary,
)

__all__ = [
    "ColumnProfile",
    "ColumnSpec",
    "DataIngestionError",
    "DatasetNotFoundError",
    "DatasetProfile",
    "DatasetSpec",
    "IngestionBundle",
    "IngestedDataset",
    "ProfileReportPaths",
    "SchemaValidationError",
    "TrendGuardDataIngestor",
    "ValidationIssue",
    "ValidationSummary",
]

