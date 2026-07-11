# CLAUDE.md — Workforce Data Pipeline

Guidance for AI coding agents (and humans) working in this repo. Read this first.

## What this is

An end-to-end ELT pipeline: generate raw shift data → load a DuckDB warehouse → transform
into a tested dbt star-schema → orchestrate daily with Airflow → export an ML feature table.
Part of the **Workforce Analytics Suite** (feeds `../calloff-predictor` and `../shiftboard`).

Built by directing an AI agent and reviewing each change. Schema and data-flow correctness is
the whole point of this repo — protect the model grain and the tests.

## Stack

Python · pandas · DuckDB (local warehouse) · dbt (dbt-duckdb) · Apache Airflow.

## Commands

```bash
pip install -r requirements.txt
python scripts/run_pipeline.py     # generate -> load -> dbt build -> export
pytest -q                          # data-quality tests on the raw extracts
cd dbt && dbt build --profiles-dir .  # models + 9 data tests
```

## Data flow / where things live

```
scripts/generate_raw.py    synthesizes stores, employees, shifts, punches, calloffs (seed=42)
scripts/load_warehouse.py  loads raw CSVs into raw.* in DuckDB (wipes stale db/wal first)
scripts/run_pipeline.py    orchestrates the full run (mirrors the Airflow DAG)
dbt/models/staging/        stg_* views: light typing/cleaning over raw.*
dbt/models/marts/          dim_employee, dim_date, fct_shifts, agg_calloff_rate_by_store_week
dbt/profiles.yml           DuckDB target (swap here for BigQuery/Snowflake/Redshift)
airflow/dags/              daily DAG: generate -> load -> dbt build -> export
data/exports/              ml_calloff_dataset.csv — the contract with the ML project
warehouse/                 workforce.duckdb (gitignored — regenerate any time)
```

## Model grain (don't break)

- `fct_shifts` is **one row per scheduled shift**, with `is_calloff` as the 0/1 measure.
- `dim_employee` is one row per employee; `dim_date` is a generated calendar spine.
- The ML export joins `fct_shifts` to `dim_employee`. If you add columns, keep the grain and
  update the export query in `run_pipeline.py` (`export_ml`).

## Conventions

- dbt: staging = views, marts = tables. Every primary key gets `unique` + `not_null` tests;
  `fct_shifts.employee_id` has a `relationships` test to `dim_employee`.
- Warehouse files are artifacts — gitignored and regenerated; never commit `*.duckdb`/`*.wal`.
- Generation is deterministic (`random.seed(42)`); keep it reproducible.

## Definition of done

`pytest -q` passes and `python scripts/run_pipeline.py` finishes with dbt reporting
**PASS=17** (4 tables + 4 views + 9 tests).
