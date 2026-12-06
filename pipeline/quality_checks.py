"""
NebulaDocs - Data Quality Checks
Validates raw customer records and routes failing records to quarantine.
"""

from pathlib import Path
import pandas as pd


def get_default_paths() -> tuple[Path, Path]:
    """Get default input and output paths relative to project root."""
    project_root = Path(__file__).resolve().parent.parent
    raw_path = project_root / "data" / "raw" / "customers_dirty.csv"
    quarantine_path = project_root / "data" / "quarantine" / "rejected_rows.csv"
    return raw_path, quarantine_path


def validate_customer_data(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Validate customer data against quality rules:
    - customer_id must not be missing/null/empty
    - age must be between 0 and 120 (inclusive)

    Returns:
        tuple[pd.DataFrame, pd.DataFrame]: (valid_df, rejected_df)
    """
    # 1. Check for missing/null/empty customer_id
    missing_id_mask = (
        df["customer_id"].isna()
        | (df["customer_id"].astype(str).str.strip() == "")
        | (df["customer_id"].astype(str).str.lower().isin(["nan", "none", "null"]))
    )

    # 2. Check for invalid age (< 0 or > 120, or non-numeric)
    numeric_age = pd.to_numeric(df["age"], errors="coerce")
    invalid_age_mask = numeric_age.isna() | (numeric_age < 0) | (numeric_age > 120)

    # Any failure routes to quarantine
    quarantine_mask = missing_id_mask | invalid_age_mask

    # Build failure reasons
    reasons = []
    for idx, is_quarantined in quarantine_mask.items():
        if not is_quarantined:
            reasons.append(None)
            continue

        fail_parts = []
        if missing_id_mask.loc[idx]:
            fail_parts.append("Missing customer_id")

        if invalid_age_mask.loc[idx]:
            val = df.loc[idx, "age"]
            fail_parts.append(f"Invalid age: {val} (must be between 0 and 120)")

        reasons.append("; ".join(fail_parts))

    # Split into valid and rejected DataFrames
    valid_df = df[~quarantine_mask].copy().reset_index(drop=True)

    rejected_df = df[quarantine_mask].copy().reset_index(drop=True)
    rejected_reasons = [r for r in reasons if r is not None]
    rejected_df["failure_reason"] = rejected_reasons

    return valid_df, rejected_df


def run_quality_checks(
    input_path: Path | str | None = None,
    quarantine_path: Path | str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Execute quality checks on raw customers dataset.
    Saves rejected rows to data/quarantine/rejected_rows.csv.
    """
    default_input, default_quarantine = get_default_paths()
    input_file = Path(input_path) if input_path else default_input
    quarantine_file = Path(quarantine_path) if quarantine_path else default_quarantine

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found at {input_file.resolve()}")

    df = pd.read_csv(input_file)
    valid_df, rejected_df = validate_customer_data(df)

    # Ensure quarantine directory exists and export rejected rows
    quarantine_file.parent.mkdir(parents=True, exist_ok=True)
    rejected_df.to_csv(quarantine_file, index=False)

    print("==================================================")
    print("NebulaDocs - Quality Checks Summary")
    print("==================================================")
    print(f"Total rows inspected   : {len(df)}")
    print(f"Valid rows passed      : {len(valid_df)} ({len(valid_df) / len(df):.1%})")
    print(f"Quarantined rows       : {len(rejected_df)} ({len(rejected_df) / len(df):.1%})")
    print(f"Quarantine destination : {quarantine_file.resolve()}")
    print("==================================================")

    return valid_df, rejected_df


if __name__ == "__main__":
    run_quality_checks()
