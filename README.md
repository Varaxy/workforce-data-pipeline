# Workforce Data Pipeline

![CI](https://github.com/Varaxy/workforce-data-pipeline/actions/workflows/ci.yml/badge.svg)

An end-to-end ELT pipeline that ingests raw workforce operations data, loads it into a
DuckDB warehouse, transforms it into a tested star-schema with **dbt**, and orchestrates
the whole flow on a daily schedule with **Apache Airflow**. The clean marts feed the
[Call-Off Predictor](../calloff-predictor) (ML) and the [ShiftBoard Dashboard](../shiftboard) (web).

Part of the **Workforce Analytics Suite**.

## Architecture

```
 source CSV extracts                DuckDB warehouse                    consumers
 ┌──────────────────┐   load   ┌───────────────────────┐   dbt    ┌──────────────────┐
 │ stores           │ ───────▶ │ raw.*                 │ ───────▶ │ staging (views)  │
 │ employees        │          │  (landing tables)     │          │  stg_employees   │
 │ shifts           │          └───────────────────────┘          │  stg_shifts ...  │
 │ time_punches     │                                              └────────┬─────────┘
 │ calloffs         │                                                       │
 └──────────────────┘                                              ┌────────▼─────────┐
                                                                   │ marts (tables)   │
   Airflow DAG (daily 6am)                                         │  dim_employee    │
   generate ▶ load ▶ dbt build ▶ export                            │  dim_date        │
                                                                   │  fct_shifts      │
                                                                   │  agg_calloff_... │
                                                                   └────────┬─────────┘
                                                                            │ export
                                                          ml_calloff_dataset.csv ──▶ ML model
```

## Stack

- **DuckDB** — local analytical warehouse (swap the dbt profile for BigQuery/Snowflake/Redshift in prod)
- **dbt (dbt-duckdb)** — staging + marts models, schema/relationship/accepted-value tests, docs
- **Apache Airflow** — daily orchestration DAG
- **Python / pandas** — data generation and the warehouse loader

## Data model (star schema)

| Model | Type | Grain | Notes |
|-------|------|-------|-------|
| `stg_*` | view | source grain | light typing/cleaning over `raw.*` |
| `dim_employee` | table | one row per employee | store, region, tenure |
| `dim_date` | table | one row per calendar day | generated date spine, weekend flag |
| `fct_shifts` | table | one row per scheduled shift | `is_calloff` measure + features |
| `agg_calloff_rate_by_store_week` | table | store × week | BI-ready call-off rate |

## Quickstart

```bash
pip install -r requirements.txt
python scripts/run_pipeline.py         # generate -> load -> dbt build -> export
```

On macOS/Linux you can use the shortcuts `make install` and `make run`. This produces:
- `warehouse/workforce.duckdb` — the built warehouse (gitignored; regenerate any time)
- `data/exports/ml_calloff_dataset.csv` — the feature table consumed by the ML project

Run steps individually with `make generate`, `make load`, `make build`, `make export`.

### Run the orchestrated DAG (optional)

```bash
export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)/airflow/dags
export WORKFORCE_PIPELINE_ROOT=$(pwd)
airflow standalone        # then trigger `workforce_analytics_pipeline` in the UI
```

## dbt tests

`dbt build` runs 9 data tests alongside the models — uniqueness and not-null on every
primary key, a `relationships` test from `fct_shifts.employee_id` to `dim_employee`, and an
`accepted_values` test on `is_calloff`. All pass on the generated dataset.

## Dataset

Synthetic but realistic: 4 stores, ~93 employees, ~8,700 scheduled shifts over a 180-day
window, with a ~33% call-off rate. Call-offs are driven by latent factors (employee
reliability, tenure, day of week, recent call-off streak, department, store, season) so the
downstream model has genuine signal to learn. No real or personal data is used.

## Why DuckDB

DuckDB runs the warehouse locally with zero infrastructure, so the project is fully
reproducible from a clean clone. Because dbt targets are swappable, the same models run
unchanged against BigQuery, Snowflake, or Redshift by editing only `dbt/profiles.yml`.
