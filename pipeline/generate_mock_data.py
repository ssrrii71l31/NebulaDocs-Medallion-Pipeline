"""
NebulaDocs - Mock Data Generator
Generates synthetic dirty customer data for Cloud Data Engineering pipeline testing.
Uses `faker` and `pandas` when available, with a built-in standard library fallback
so the generator can execute immediately even in fresh environments.
"""

import csv
import datetime
from pathlib import Path
import random

# Try importing third-party libraries (faker, pandas, numpy)
try:
    from faker import Faker
    import numpy as np
    import pandas as pd
    HAS_PACKAGES = True
except ImportError:
    HAS_PACKAGES = False


# Fallback data pools for realistic data when faker is not installed
FIRST_NAMES = [
    "Aarav", "Aditi", "Rohan", "Pooja", "Vikram", "Sneha", "Rahul", "Priya",
    "Ananya", "Arjun", "Kavya", "Siddharth", "Neha", "Karan", "Divya", "Amit",
    "Sunita", "Deepak", "Meera", "Suresh", "Anita", "Manish", "Swati", "Rajesh"
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Gupta", "Singh", "Kumar", "Iyer", "Nair",
    "Reddy", "Chopra", "Mehta", "Joshi", "Bhat", "Deshmukh", "Mukherjee", "Das"
]

EMAIL_DOMAINS = [
    "gmail.com", "yahoo.co.in", "outlook.com", "hotmail.com", "icloud.com", "nebuladocs.io"
]


def generate_aadhaar_number() -> str:

    """
    Generate a realistic 12-digit Aadhaar number formatted with spaces (XXXX XXXX XXXX).
    According to UIDAI standards, an Aadhaar number is a 12-digit identity number
    that does not start with 0 or 1.
    """
    first_digit = str(random.randint(2, 9))
    remaining_digits = "".join([str(random.randint(0, 9)) for _ in range(11)])
    raw = f"{first_digit}{remaining_digits}"
    return f"{raw[:4]} {raw[4:8]} {raw[8:]}"


def generate_mock_data(
    num_records: int = 500,
    output_path: Path | str | None = None,
    seed: int = 42,
):
    """
    Generate customer mock data with intentional anomalies:
    - 10% missing customer_ids
    - 10% invalid ages (e.g., negative values like -5 or extreme values like 150)
    - Realistic 12-digit Aadhaar numbers

    Saves the output to data/raw/customers_dirty.csv.
    """
    random.seed(seed)

    if output_path is None:
        project_root = Path(__file__).resolve().parent.parent
        output_path = project_root / "data" / "raw" / "customers_dirty.csv"
    else:
        output_path = Path(output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 10% anomaly indices (50 out of 500)
    num_anomalies = int(num_records * 0.10)
    missing_id_indices = set(random.sample(range(num_records), k=num_anomalies))
    invalid_age_indices = set(random.sample(range(num_records), k=num_anomalies))

    records = []

    if HAS_PACKAGES:
        fake = Faker(locale=["en_IN", "en_US"])
        Faker.seed(seed)
        np.random.seed(seed)

        for i in range(num_records):
            customer_id = None if i in missing_id_indices else f"CUST-{10001 + i:05d}"
            full_name = fake.name()
            email = fake.email()
            phone = f"+91 {random.choice(['6', '7', '8', '9'])}{random.randint(100000000, 999999999)}"
            aadhaar_number = generate_aadhaar_number()

            if i in invalid_age_indices:
                age = random.choice([-5, -1, -12, 0, 145, 150, 180, 220, 999])
            else:
                age = random.randint(18, 75)

            signup_date = fake.date_between(start_date="-3y", end_date="today").isoformat()

            records.append({
                "customer_id": customer_id,
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "aadhaar_number": aadhaar_number,
                "age": age,
                "signup_date": signup_date,
            })

        df = pd.DataFrame(records)
        df.to_csv(output_path, index=False)

        missing_count = int(df["customer_id"].isna().sum())
        invalid_age_count = int(((df["age"] < 18) | (df["age"] > 100)).sum())
        total_count = len(df)
        engine_used = "pandas & faker"
    else:
        # Standard library fallback (csv, random, datetime)
        today = datetime.date.today()
        three_years_ago = today - datetime.timedelta(days=3 * 365)
        total_days = (today - three_years_ago).days

        for i in range(num_records):
            customer_id = "" if i in missing_id_indices else f"CUST-{10001 + i:05d}"
            fname = random.choice(FIRST_NAMES)
            lname = random.choice(LAST_NAMES)
            full_name = f"{fname} {lname}"
            email = f"{fname.lower()}.{lname.lower()}{random.randint(10, 999)}@{random.choice(EMAIL_DOMAINS)}"
            phone = f"+91 {random.choice(['6', '7', '8', '9'])}{random.randint(100000000, 999999999)}"
            aadhaar_number = generate_aadhaar_number()

            if i in invalid_age_indices:
                age = random.choice([-5, -1, -12, 0, 145, 150, 180, 220, 999])
            else:
                age = random.randint(18, 75)

            rand_day_offset = random.randint(0, total_days)
            signup_date = (three_years_ago + datetime.timedelta(days=rand_day_offset)).isoformat()

            records.append({
                "customer_id": customer_id,
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "aadhaar_number": aadhaar_number,
                "age": age,
                "signup_date": signup_date,
            })

        fieldnames = ["customer_id", "full_name", "email", "phone", "aadhaar_number", "age", "signup_date"]
        with open(output_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)

        missing_count = sum(1 for r in records if not r["customer_id"])
        invalid_age_count = sum(1 for r in records if r["age"] < 18 or r["age"] > 100)
        total_count = len(records)
        engine_used = "standard library fallback (faker/pandas not installed)"

    print("==================================================")
    print("NebulaDocs - Mock Customer Data Generation Summary")
    print("==================================================")
    print(f"Engine used             : {engine_used}")
    print(f"Total records generated : {total_count}")
    print(f"Missing customer_ids    : {missing_count} ({missing_count / total_count:.1%})")
    print(f"Invalid ages (<18, >100): {invalid_age_count} ({invalid_age_count / total_count:.1%})")
    print(f"Destination             : {output_path.resolve()}")
    print("==================================================")

    return records


if __name__ == "__main__":
    generate_mock_data()
