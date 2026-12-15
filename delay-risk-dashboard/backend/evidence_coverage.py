"""Register-only evidence coverage, matching the existing scored-CSV API."""

import pandas as pd

# Same six reporting flags and thresholds as api/main.py's query_projects.
# This metadata is computed on a copy after model inference, never used as
# additional model input or as a substitute for label confidence.
MISSING_FLAGS = (
    "time_overrun_months_was_missing",
    "physical_progress_pct_was_missing",
    "land_required_ha_was_missing",
    "delay_reason_was_missing",
    "extracted_scheduled_date_was_missing",
    "original_completion_date_was_missing",
)


def _is_missing(value):
    if pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    return bool(value)


def add_evidence_coverage(rows: pd.DataFrame) -> pd.DataFrame:
    """Add the dashboard's coverage band and count without mutating source rows."""
    result = rows.copy()
    counts = pd.Series(0, index=result.index, dtype="int64")
    for flag in MISSING_FLAGS:
        if flag in result:
            counts += result[flag].map(_is_missing).astype("int64")
    result["missing_field_count"] = counts
    result["data_completeness"] = counts.map(
        lambda count: "Complete Data" if count == 0 else "Partial Data" if count <= 2 else "Sparse Data"
    )
    return result
