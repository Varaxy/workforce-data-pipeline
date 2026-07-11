"""
load_warehouse.py
Loads raw CSVs into the DuckDB warehouse under a `raw` schema.
DuckDB acts as the local analytical warehouse (swap for BigQuery/Snowflake in prod).
"""
import duckdb, os, glob

HERE = os.path.dirname(__file__)
RAW = os.path.join(HERE, "..", "data", "raw")
DB  = os.path.join(HERE, "..", "warehouse", "workforce.duckdb")
os.makedirs(os.path.dirname(DB), exist_ok=True)

# start from a clean warehouse: remove any stale DB / WAL from a previous run
for stale in (DB, DB + ".wal"):
    if os.path.exists(stale):
        os.remove(stale)

con = duckdb.connect(DB)
con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
for csv_path in sorted(glob.glob(os.path.join(RAW, "*.csv"))):
    table = os.path.splitext(os.path.basename(csv_path))[0]
    con.execute(f"CREATE OR REPLACE TABLE raw.{table} AS SELECT * FROM read_csv_auto(?, header=true);", [csv_path])
    n = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
    print(f"loaded raw.{table:<14} {n:>6} rows")
con.close()
print("warehouse load complete ->", os.path.relpath(DB))
