.PHONY: all data db analysis serve clean

all: db analysis

data:
	python etl/download_data.py

db:
	python etl/build_db.py

analysis:
	python analysis/run_queries.py

serve:
	python -m http.server -d docs 8000

clean:
	rm -f data/processed/food_inflation.db data/processed/etl_checks.json docs/data.json
	rm -rf reports/csv
