import sys
import pandas as pd
from sqlalchemy import create_engine, text


import sys
import pandas as pd
from sqlalchemy import create_engine, text

DB_HOST     = "127.0.0.1"
DB_PORT     = 3306
DB_USER     = "root"
DB_PASSWORD = "root1234"
DB_NAME     = "superstore"
CSV_PATH    = "/Users/ahmededrik/Desktop/ETL Pipeline Project/sample_-_superstore.csv"

print("=" * 55)
print("  ETL Pipeline — Step 1: Setup & Connection Check")
print("=" * 55)

print("\n[1] Connecting to MySQL to create database...")
try:
    temp_engine = create_engine(
        f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}"
    )
    with temp_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}"))
        conn.commit()
    print(f"    ✓  Database '{DB_NAME}' is ready.")
except Exception as e:
    print(f"    ✗  Could not connect: {e}")
    sys.exit(1)

print("\n[2] Connecting to 'superstore' database...")
try:
    engine = create_engine(
        f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    with engine.connect() as conn:
        result = conn.execute(text("SELECT VERSION()"))
        version = result.fetchone()[0]
    print(f"    ✓  Connected. MySQL version: {version}")
except Exception as e:
    print(f"    ✗  Failed: {e}")
    sys.exit(1)

print("\n[3] Loading Superstore CSV...")
try:
    df = pd.read_csv(CSV_PATH, nrows=5)
    print(f"    ✓  CSV loaded. Shape: {df.shape}")
    print(f"    ✓  Columns: {list(df.columns)}")
except FileNotFoundError:
    print(f"    ✗  CSV not found at: {CSV_PATH}")
    sys.exit(1)

print("\n[4] Writing 5 test rows to MySQL...")
try:
    df.to_sql("raw_test", con=engine, if_exists="replace", index=False)
    print("    ✓  Test rows written successfully.")
except Exception as e:
    print(f"    ✗  Write failed: {e}")
    sys.exit(1)

print("\n[5] Reading back from MySQL...")
try:
    with engine.connect() as conn:
        result = conn.execute(text("SELECT `Order ID`, `Customer Name`, Sales FROM raw_test"))
        rows = result.fetchall()
    print("    ✓  Read back OK. Sample rows:")
    print(f"\n    {'Order ID':<22} {'Customer Name':<20} {'Sales':>8}")
    print("    " + "-" * 52)
    for row in rows:
        print(f"    {row[0]:<22} {row[1]:<20} {row[2]:>8.2f}")
except Exception as e:
    print(f"    ✗  Read failed: {e}")
    sys.exit(1)

print("""
═══════════════════════════════════════════════════════
  ✓  Step 1 complete! Your setup is working.
  Next step → Step 2: Extract & Explore the full CSV
═══════════════════════════════════════════════════════
""")