"""
run_pipeline.py
End-to-end pipeline runner (no Airflow required):
  1) generate raw CSVs   2) load DuckDB warehouse
  3) dbt build (models + tests)   4) export ML dataset from marts
Mirrors the Airflow DAG in airflow/dags/workforce_dag.py.
"""
import subprocess, sys, os, duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DBT  = os.path.join(ROOT, "dbt")
DB   = os.path.join(ROOT, "warehouse", "workforce.duckdb")

def step(msg): print(f"\n=== {msg} ===")

def sh(cmd, cwd=None):
    print("$", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)

def main():
    step("1/4 generate raw data");   sh([sys.executable, os.path.join(HERE,"generate_raw.py")])
    step("2/4 load warehouse");      sh([sys.executable, os.path.join(HERE,"load_warehouse.py")])
    step("3/4 dbt build");           sh(["dbt","build","--no-partial-parse","--profiles-dir","."], cwd=DBT)
    step("4/4 export ML dataset");   export_ml()
    print("\nPipeline complete.")

def export_ml():
    out = os.path.join(ROOT,"data","exports","ml_calloff_dataset.csv")
    con = duckdb.connect(DB, read_only=True)
    df = con.execute("""
        select f.shift_id, f.shift_date, f.employee_id, f.store_id, f.department, f.role,
               f.scheduled_hours, f.start_hour, f.tenure_days_at_shift, f.day_of_week,
               f.is_weekend, e.employment_type, e.region, f.is_calloff as label_called_off
        from main_marts.fct_shifts f
        left join main_marts.dim_employee e on f.employee_id = e.employee_id
        order by f.shift_date, f.shift_id
    """).df()
    con.close(); df.to_csv(out, index=False)
    print(f"exported {len(df)} rows -> {os.path.relpath(out, ROOT)}")

if __name__ == "__main__":
    main()
