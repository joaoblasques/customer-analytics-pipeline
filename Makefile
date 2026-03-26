.PHONY: build up down restart logs shell dbt-run dbt-test dbt-docs dbt-docs-serve generate-data load-data

# Docker
build:
	docker compose build

up:
	docker compose up -d --build

down:
	docker compose down

restart:
	docker compose down && docker compose up -d --build

logs:
	docker compose logs -f

shell:
	docker exec -it customer-analytics-pipeline bash

# Data pipeline (run inside container)
generate-data:
	docker exec customer-analytics-pipeline \
		uv run python3 /home/airflow/scripts/generate_data.py --sf 0.1

load-data:
	docker exec customer-analytics-pipeline \
		uv run python3 /home/airflow/scripts/load_data.py

dbt-run:
	docker exec customer-analytics-pipeline \
		uv run dbt run --profiles-dir /home/airflow/dbt/ --project-dir /home/airflow/dbt/

dbt-test:
	docker exec customer-analytics-pipeline \
		uv run dbt test --profiles-dir /home/airflow/dbt/ --project-dir /home/airflow/dbt/

dbt-docs:
	docker exec customer-analytics-pipeline \
		uv run dbt docs generate --profiles-dir /home/airflow/dbt/ --project-dir /home/airflow/dbt/

dbt-docs-serve:
	docker exec -d customer-analytics-pipeline \
		uv run dbt docs serve \
			--profiles-dir /home/airflow/dbt/ \
			--project-dir /home/airflow/dbt/ \
			--port 8081 --no-browser

dashboard:
	docker exec customer-analytics-pipeline \
		uv run python3 /home/airflow/scripts/dashboard.py
