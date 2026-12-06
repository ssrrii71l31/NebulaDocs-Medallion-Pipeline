# NebulaDocs — Zero-Gravity Cloud Data Engineering & PII Scrubber

Automated enterprise data ingestion, PII masking, and Medallion Lakehouse pipeline built with Python, Microsoft Presidio, DuckDB, Google BigQuery, FastAPI, and React.

## Medallion Architecture
- Bronze Layer: Raw CSV ingestion & schema validation (`bronze_raw_customers`)
- Silver Layer: Quarantine isolation + Microsoft Presidio & Indian Aadhaar PII masking (`silver_clean_customers`)
- Gold Layer: Business intelligence & data quality analytics synced to DuckDB & Google BigQuery (`gold_age_distribution`)

## Quick Start
./start_nebuladocs.sh