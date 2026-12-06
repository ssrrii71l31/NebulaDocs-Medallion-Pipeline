"""
NebulaDocs - PII Scrubber
Uses Microsoft Presidio (AnalyzerEngine & AnonymizerEngine) to detect and mask PII
(email, phone, and 12-digit Aadhaar numbers) on quality-checked customer data.
"""

import json
import logging
from pathlib import Path
import pandas as pd

# Suppress tldextract network calls/warnings in offline/sandboxed environments
logging.getLogger("tldextract").setLevel(logging.CRITICAL)

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_anonymizer import AnonymizerEngine

# Support relative import if executed as module or direct import if run as script
try:
    from pipeline.quality_checks import run_quality_checks
except ImportError:
    from quality_checks import run_quality_checks


def build_pii_engines() -> tuple[AnalyzerEngine, AnonymizerEngine]:
    """
    Initialize Presidio AnalyzerEngine and AnonymizerEngine with a custom
    PatternRecognizer for 12-digit Aadhaar numbers (both spaced and compact formats).
    """
    analyzer = AnalyzerEngine()

    # Custom PatternRecognizer for 12-digit Aadhaar numbers (\d{4}\s\d{4}\s\d{4})
    aadhaar_pattern_spaced = Pattern(
        name="aadhaar_pattern_spaced",
        regex=r"\b\d{4}\s\d{4}\s\d{4}\b",
        score=0.85,
    )
    aadhaar_pattern_compact = Pattern(
        name="aadhaar_pattern_compact",
        regex=r"\b[2-9]\d{11}\b",
        score=0.85,
    )
    aadhaar_recognizer = PatternRecognizer(
        supported_entity="AADHAAR_NUMBER",
        patterns=[aadhaar_pattern_spaced, aadhaar_pattern_compact],
    )
    analyzer.registry.add_recognizer(aadhaar_recognizer)

    anonymizer = AnonymizerEngine()
    return analyzer, anonymizer


def mask_field(
    text: str,
    entity_type: str,
    analyzer: AnalyzerEngine,
    anonymizer: AnonymizerEngine,
    score_threshold: float = 0.3,
) -> str:
    """Mask a single text field if matching the specified PII entity."""
    if pd.isna(text) or not str(text).strip():
        return text

    text_str = str(text)
    results = analyzer.analyze(
        text=text_str,
        entities=[entity_type],
        language="en",
        score_threshold=score_threshold,
    )

    if results:
        anonymized = anonymizer.anonymize(text=text_str, analyzer_results=results)
        return anonymized.text

    return text_str


def scrub_pii(
    valid_df: pd.DataFrame,
    analyzer: AnalyzerEngine | None = None,
    anonymizer: AnonymizerEngine | None = None,
) -> pd.DataFrame:
    """
    Mask email, phone, and aadhaar_number columns in the valid DataFrame.
    """
    if analyzer is None or anonymizer is None:
        analyzer, anonymizer = build_pii_engines()

    clean_df = valid_df.copy()

    # Mask email, phone, and aadhaar_number
    if "email" in clean_df.columns:
        clean_df["email"] = clean_df["email"].apply(
            lambda val: mask_field(val, "EMAIL_ADDRESS", analyzer, anonymizer)
        )

    if "phone" in clean_df.columns:
        clean_df["phone"] = clean_df["phone"].apply(
            lambda val: mask_field(val, "PHONE_NUMBER", analyzer, anonymizer)
        )

    if "aadhaar_number" in clean_df.columns:
        clean_df["aadhaar_number"] = clean_df["aadhaar_number"].apply(
            lambda val: mask_field(val, "AADHAAR_NUMBER", analyzer, anonymizer)
        )

    return clean_df


def run_pii_pipeline(
    raw_csv: Path | str | None = None,
    quarantine_csv: Path | str | None = None,
    clean_csv: Path | str | None = None,
) -> tuple[pd.DataFrame, dict]:
    """
    End-to-end execution:
    1. Runs quality checks to quarantine invalid rows.
    2. Scrubs PII from valid rows.
    3. Saves final clean dataset to data/clean/customers_clean.csv.
    4. Prints and returns a JSON summary.
    """
    project_root = Path(__file__).resolve().parent.parent

    if raw_csv is None:
        raw_csv = project_root / "data" / "raw" / "customers_dirty.csv"
    if quarantine_csv is None:
        quarantine_csv = project_root / "data" / "quarantine" / "rejected_rows.csv"
    if clean_csv is None:
        clean_csv = project_root / "data" / "clean" / "customers_clean.csv"

    raw_path = Path(raw_csv)
    quarantine_path = Path(quarantine_csv)
    clean_path = Path(clean_csv)

    # Step 1: Run quality checks
    valid_df, rejected_df = run_quality_checks(raw_path, quarantine_path)

    # Step 2: Scrub PII on valid rows
    analyzer, anonymizer = build_pii_engines()
    clean_df = scrub_pii(valid_df, analyzer, anonymizer)

    # Step 3: Save clean dataset
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(clean_path, index=False)

    # Step 4: Generate and print JSON summary
    total_count = len(valid_df) + len(rejected_df)
    clean_count = len(clean_df)
    quarantined_count = len(rejected_df)

    summary = {
        "total_rows": total_count,
        "clean_rows": clean_count,
        "quarantined_rows": quarantined_count,
        "clean_percentage": round((clean_count / total_count) * 100, 2) if total_count else 0.0,
        "quarantined_percentage": round((quarantined_count / total_count) * 100, 2) if total_count else 0.0,
        "clean_file": str(clean_path.resolve()),
        "quarantine_file": str(quarantine_path.resolve()),
    }

    print("\n--- JSON SUMMARY ---")
    print(json.dumps(summary, indent=2))
    print("--------------------\n")

    return clean_df, summary


if __name__ == "__main__":
    run_pii_pipeline()
