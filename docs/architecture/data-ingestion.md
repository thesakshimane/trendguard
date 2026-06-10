# TrendGuard Data Ingestion Module

This document describes the production ingestion module used to load, validate, and profile the source datasets for TrendGuard.

## Purpose

The ingestion layer has four jobs:

1. Load both datasets from `data/`
2. Validate each CSV against a declared schema
3. Detect missing values and malformed fields
4. Generate a reproducible profiling report

The implementation lives in `ml/src/data/`.

## Datasets Covered

### Dataset 1

Files:

- `data/data1/train.csv`
- `data/data1/validation.csv`
- `data/data1/test.csv`

Expected columns:

- `user_id`
- `status_id`
- `screen_name`
- `account.type`
- `class_type`

### Dataset 2

File:

- `data/data2/bot_detection_data.csv`

Expected columns:

- `User ID`
- `Username`
- `Tweet`
- `Retweet Count`
- `Mention Count`
- `Follower Count`
- `Verified`
- `Bot Label`
- `Location`
- `Created At`
- `Hashtags`

## Validation Rules

The ingestion module checks:

- all required headers exist
- each required field is not empty
- values match the declared type
- boolean values are parsed safely
- datetime values follow supported timestamp formats
- optional fields are allowed to be empty

The validation report includes:

- missing columns
- extra columns
- empty required cell counts
- row-level validation issues

## Missing Value Policy

The module treats the following as missing:

- empty string
- `NA`
- `N/A`
- `null`
- `none`
- `nan`

This is important because CSV files often encode missing values in more than one way.

## Profiling Output

The profiling report contains:

- row count
- column count
- duplicate row count
- missing-value rates per column
- unique value counts
- top categorical values
- numeric summaries for numeric columns
- datetime ranges for timestamp columns
- sample rows
- label distribution

Two files are generated:

- `data_ingestion_profile.json`
- `data_ingestion_profile.md`

## Module Entry Point

The main class is:

`TrendGuardDataIngestor`

Typical usage:

```python
from pathlib import Path

from data.ingestion import TrendGuardDataIngestor

ingestor = TrendGuardDataIngestor(base_data_dir=Path("data"))
bundle = ingestor.load_all()
report_paths = ingestor.generate_profiling_report(bundle)
```

## Why This Design

The ingestion layer is implemented without pandas so it can run in restricted environments and still remain deterministic and testable.

The code separates:

- schema definitions
- ingestion logic
- report generation
- custom exceptions

That separation makes the system easier to extend later when feature engineering and graph construction start depending on the same cleaned input.

## Extension Points

Future work can add:

- additional dataset versions
- stricter semantic validation
- schema auto-discovery
- data drift comparisons across versions
- backend endpoints to expose ingestion status

