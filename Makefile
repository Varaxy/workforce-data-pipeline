.PHONY: install run generate load build export clean
install:
	pip install -r requirements.txt
run:
	python scripts/run_pipeline.py
generate:
	python scripts/generate_raw.py
load:
	python scripts/load_warehouse.py
build:
	cd dbt && dbt build --no-partial-parse
export:
	python -c "from scripts.run_pipeline import export_ml; export_ml()"
clean:
	rm -f warehouse/*.duckdb warehouse/*.wal
