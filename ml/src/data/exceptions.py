"""Custom exceptions for the TrendGuard ingestion layer."""


class DataIngestionError(Exception):
    """Base class for ingestion-related failures."""


class DatasetNotFoundError(DataIngestionError):
    """Raised when an expected dataset file is missing."""


class SchemaValidationError(DataIngestionError):
    """Raised when a dataset does not satisfy the declared schema."""


class ProfilingError(DataIngestionError):
    """Raised when profiling cannot be completed."""

