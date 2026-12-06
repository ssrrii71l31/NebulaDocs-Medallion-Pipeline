import os
import shutil
import subprocess
import duckdb
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="NebulaDocs Cloud Data Pipeline API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "data/nebuladocs.duckdb"
GCP_KEY_PATH = "gcp-key.json"


def get_con():
    return duckdb.connect(DB_PATH, read_only=True)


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


@app.get("/api/stats")
def get_stats():
    cloud_status = "BigQuery Connected" if os.path.exists(GCP_KEY_PATH) else "Local DuckDB"
    if not os.path.exists(DB_PATH):
        return {
            "status": "empty",
            "cloud_sync": cloud_status,
            "total_rows": 0,
            "clean_rows": 0,
            "quarantined_rows": 0,
        }

    con = get_con()
    try:
        clean_count = con.execute("SELECT COUNT(*) FROM clean_customers").fetchone()[0]
    except Exception:
        clean_count = 0
    try:
        quar_count = con.execute("SELECT COUNT(*) FROM quarantined_customers").fetchone()[0]
    except Exception:
        quar_count = 0
    try:
        audit_row = con.execute(
            "SELECT run_timestamp, total_rows, clean_rows, quarantined_rows FROM audit_logs ORDER BY run_timestamp DESC LIMIT 1"
        ).fetchone()
    except Exception:
        audit_row = None
    con.close()

    total_rows = audit_row[1] if audit_row else (clean_count + quar_count)
    return {
        "status": "success",
        "cloud_sync": cloud_status,
        "total_rows": total_rows,
        "clean_rows": clean_count,
        "quarantined_rows": quar_count,
        "latest_audit": {
            "run_timestamp": audit_row[0] if audit_row else "",
            "total_rows": total_rows,
            "clean_rows": clean_count,
            "quarantined_rows": quar_count,
        },
    }


@app.get("/api/gold-analytics")
def get_gold_analytics():
    if not os.path.exists(DB_PATH):
        return {"age_distribution": [], "failure_reasons": [], "quality_score": 0}

    con = get_con()
    try:
        clean_df = con.execute("SELECT * FROM clean_customers").fetchdf()
        if not clean_df.empty and "age" in clean_df.columns:
            clean_df["age_group"] = clean_df["age"].apply(classify_age_group)
            age_summary = (
                clean_df.groupby("age_group")
                .size()
                .reset_index(name="customer_count")
                .sort_values("age_group")
            )
            age_data = age_summary.to_dict(orient="records")
        else:
            age_data = []
    except Exception:
        age_data = []

    try:
        quar_df = con.execute("SELECT * FROM quarantined_customers").fetchdf()
        if "failure_reason" in quar_df.columns and not quar_df.empty:
            reason_counts = quar_df["failure_reason"].value_counts().reset_index()
            reason_counts.columns = ["reason", "count"]
            failure_data = reason_counts.to_dict(orient="records")
        else:
            failure_data = []
    except Exception:
        failure_data = []

    try:
        clean_count = con.execute("SELECT COUNT(*) FROM clean_customers").fetchone()[0]
        quar_count = con.execute("SELECT COUNT(*) FROM quarantined_customers").fetchone()[0]
        total = clean_count + quar_count
        quality_score = round((clean_count / total) * 100, 1) if total > 0 else 0
    except Exception:
        quality_score = 0

    con.close()
    return {
        "age_distribution": age_data,
        "failure_reasons": failure_data,
        "quality_score": quality_score,
    }


@app.get("/api/clean-data")
def get_clean_data():
    if not os.path.exists(DB_PATH):
        return []
    con = get_con()
    try:
        df = con.execute("SELECT * FROM clean_customers LIMIT 100").fetchdf().fillna("")
        records = df.to_dict(orient="records")
    except Exception:
        records = []
    con.close()
    return records


@app.get("/api/quarantine")
def get_quarantine_data():
    if not os.path.exists(DB_PATH):
        return []
    con = get_con()
    try:
        df = con.execute("SELECT * FROM quarantined_customers LIMIT 100").fetchdf().fillna("")
        records = df.to_dict(orient="records")
    except Exception:
        records = []
    con.close()
    return records


@app.post("/api/upload-and-run")
async def upload_and_run(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    os.makedirs("data/raw", exist_ok=True)
    raw_target = "data/raw/customers_dirty.csv"
    with open(raw_target, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    for script in ["pipeline/quality_checks.py", "pipeline/pii_scrubber.py", "pipeline/warehouse_loader.py"]:
        if os.path.exists(script):
            subprocess.run(["python3", script], check=False)

    return get_stats()