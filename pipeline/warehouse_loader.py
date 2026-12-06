import os
from datetime import datetime
import duckdb
import pandas as pd

DB_PATH = "data/nebuladocs.duckdb"
RAW_CSV = "data/raw/customers_dirty.csv"
CLEAN_CSV = "data/clean/customers_clean.csv"
QUARANTINE_CSV = "data/quarantine/rejected_rows.csv"
GCP_KEY_PATH = "gcp-key.json"
PROJECT_ID = "nebuladocs-hcl-442109"
DATASET_ID = "nebuladocs_warehouse"


def classify_age_group(age):
    try:
        age = int(float(age))
        if age <= 25:
            return "18-25"
        elif age <= 40:
            return "26-40"
        elif age <= 60:
            return "41-60"
        else:
            return "60+"
    except Exception:
        return "Unknown"


def load_warehouse():
    os.makedirs("data", exist_ok=True)
    con = duckdb.connect(DB_PATH)

    raw_df = pd.read_csv(RAW_CSV) if os.path.exists(RAW_CSV) else pd.DataFrame()
    clean_df = pd.read_csv(CLEAN_CSV) if os.path.exists(CLEAN_CSV) else pd.DataFrame()
    quarantine_df = (
        pd.read_csv(QUARANTINE_CSV) if os.path.exists(QUARANTINE_CSV) else pd.DataFrame()
    )

    # 1. BRONZE LAYER (Raw Ingested Data)
    con.execute("DROP TABLE IF EXISTS bronze_raw_customers")
    if not raw_df.empty:
        con.register("raw_view", raw_df)
        con.execute("CREATE TABLE bronze_raw_customers AS SELECT * FROM raw_view")

    # 2. SILVER LAYER (Cleaned & PII Masked Data)
    con.execute("DROP TABLE IF EXISTS clean_customers")
    con.execute("DROP TABLE IF EXISTS silver_clean_customers")
    if not clean_df.empty:
        con.register("clean_view", clean_df)
        con.execute("CREATE TABLE clean_customers AS SELECT * FROM clean_view")
        con.execute("CREATE TABLE silver_clean_customers AS SELECT * FROM clean_view")

    con.execute("DROP TABLE IF EXISTS quarantined_customers")
    if not quarantine_df.empty:
        con.register("quar_view", quarantine_df)
        con.execute("CREATE TABLE quarantined_customers AS SELECT * FROM quar_view")

    # 3. GOLD LAYER (Business & Quality Analytics)
    con.execute("DROP TABLE IF EXISTS gold_age_distribution")
    if not clean_df.empty and "age" in clean_df.columns:
        clean_df["age_group"] = clean_df["age"].apply(classify_age_group)
        age_summary = (
            clean_df.groupby("age_group")
            .size()
            .reset_index(name="customer_count")
            .sort_values("age_group")
        )
    else:
        age_summary = pd.DataFrame(columns=["age_group", "customer_count"])

    con.register("age_view", age_summary)
    con.execute("CREATE TABLE gold_age_distribution AS SELECT * FROM age_view")

    # Audit Logs
    total_rows = len(raw_df) if not raw_df.empty else (len(clean_df) + len(quarantine_df))
    clean_rows = len(clean_df)
    quarantined_rows = len(quarantine_df)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            run_timestamp VARCHAR,
            total_rows INTEGER,
            clean_rows INTEGER,
            quarantined_rows INTEGER
        )
        """
    )
    con.execute(
        "INSERT INTO audit_logs VALUES (?, ?, ?, ?)",
        [now_str, total_rows, clean_rows, quarantined_rows],
    )
    con.close()

    # 4. GOOGLE BIGQUERY CLOUD SYNC (Bronze, Silver, Gold)
    if os.path.exists(GCP_KEY_PATH):
        try:
            from google.cloud import bigquery

            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GCP_KEY_PATH
            bq_client = bigquery.Client(project=PROJECT_ID)
            dataset_ref = f"{PROJECT_ID}.{DATASET_ID}"
            bq_client.create_dataset(dataset_ref, exists_ok=True)

            job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")

            if not raw_df.empty:
                bq_client.load_table_from_dataframe(
                    raw_df.astype(str), f"{dataset_ref}.bronze_raw_customers", job_config=job_config
                ).result()
            if not clean_df.empty:
                bq_client.load_table_from_dataframe(
                    clean_df.astype(str), f"{dataset_ref}.clean_customers", job_config=job_config
                ).result()
                bq_client.load_table_from_dataframe(
                    clean_df.astype(str), f"{dataset_ref}.silver_clean_customers", job_config=job_config
                ).result()
            if not quarantine_df.empty:
                bq_client.load_table_from_dataframe(
                    quarantine_df.astype(str),
                    f"{dataset_ref}.quarantined_customers",
                    job_config=job_config,
                ).result()
            if not age_summary.empty:
                bq_client.load_table_from_dataframe(
                    age_summary, f"{dataset_ref}.gold_age_distribution", job_config=job_config
                ).result()
            print("BigQuery Medallion Sync (Bronze, Silver, Gold) Complete!")
        except Exception as e:
            print(f"BigQuery Sync Warning: {e}")

    print(
        f"Medallion Warehouse Loaded -> Bronze: {total_rows}, Silver Clean: {clean_rows}, Quarantined: {quarantined_rows}"
    )


if __name__ == "__main__":
    load_warehouse()