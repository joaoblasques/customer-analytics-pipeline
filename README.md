# customer-analytics-pipeline

Daily ELT pipeline that identifies high-value customers for sales outreach — Airflow, dbt, Spark, Docker.

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Airflow](https://img.shields.io/badge/Airflow-3.1-red)
![dbt](https://img.shields.io/badge/dbt--core-latest-orange)
![Spark](https://img.shields.io/badge/Spark-4.0-yellow)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED)

---

## Problem Statement

Ad hoc SQL on raw transaction tables doesn't scale. As order volume grows, sales teams need a consistent, automated view of customer value — not a one-off query someone runs manually each week. Without a reliable pipeline, the same data gets computed differently each time, rankings shift arbitrarily, and high-value customers get missed.

## Solution

An automated daily ELT pipeline that transforms raw TPC-H order data through a medallion dbt architecture — staging → core → sales mart — and surfaces the top 10 customers by average order value in an interactive Plotly dashboard. Airflow orchestrates the full run on a `@daily` schedule with a 4-task dependency chain that enforces quality checks before any output is generated.

---

## Architecture

```mermaid
flowchart LR
    subgraph Generate
        A[DuckDB\nTPC-H Generator] --> B[CSV Files\n/home/airflow/data]
    end

    subgraph Load
        B --> C[Spark + Iceberg\nload_data.py]
        C --> D[(prod_db\nIceberg Tables)]
    end

    subgraph Transform
        D --> E[Staging\nstg_customer / orders / lineitem\nnation / region]
        E --> F[Core\ndim_customer / fct_orders\nfct_lineitem / wide_*]
        F --> G[Sales Mart\ncustomer_outreach_metrics]
    end

    subgraph Output
        G --> H[Plotly Dashboard\nTop 10 by Avg Order Value]
    end

    subgraph Orchestration
        I[Airflow DAG\ncustomer_marketing_dag\n@daily] -.->|dbt_run → dbt_test\ndbt_docs_gen → generate_dashboard| G
    end
```

---

## DAG

```mermaid
flowchart LR
    A[dbt_run] --> B[dbt_test]
    B --> C[dbt_docs_gen]
    C --> D[generate_dashboard]
```

| Task | Tool | Description |
|---|---|---|
| `dbt_run` | dbt-spark | Materialise all models as Iceberg tables |
| `dbt_test` | dbt-spark | Run 38 data quality tests — pipeline halts on failure |
| `dbt_docs_gen` | dbt-spark | Generate dbt documentation artefacts |
| `generate_dashboard` | PySpark + Plotly | Query top-10 customers + revenue by region, write `dashboard_plot.html` |

---

## Data Model

```mermaid
erDiagram
    stg_region ||--o{ stg_nation : "region_key"
    stg_nation ||--o{ stg_customer : "nation_key"
    stg_customer ||--o{ stg_orders : "customer_key"
    stg_orders ||--o{ stg_lineitem : "order_key"

    stg_customer ||--|| dim_customer : "enriched"
    stg_orders ||--|| fct_orders : "promoted"
    stg_lineitem ||--|| fct_lineitem : "promoted"

    dim_customer ||--o{ fct_orders : "customer_key"
    fct_orders ||--o{ fct_lineitem : "order_key"
    fct_orders ||--|| wide_orders : "joined"
    fct_lineitem ||--|| wide_lineitem : "joined"

    wide_orders ||--o{ customer_outreach_metrics : "customer_key"
    wide_lineitem ||--|| order_lineitem_metrics : "order_key"
    order_lineitem_metrics ||--o{ customer_outreach_metrics : "order_key"
```

### dbt Layers

| Layer | Models | Purpose |
|---|---|---|
| **Staging** | `stg_customer`, `stg_orders`, `stg_lineitem`, `stg_nation`, `stg_region` | Rename raw columns, apply light type casting |
| **Core** | `dim_customer`, `fct_orders`, `fct_lineitem`, `wide_orders`, `wide_lineitem` | Dimensional model — fact/dim separation + denormalised wide tables |
| **Sales Mart** | `order_lineitem_metrics`, `customer_outreach_metrics`, `revenue_by_region` | Business-facing aggregates for sales outreach and regional analysis |

---

## Pipeline Run

All 4 tasks green in the Airflow UI:

![Airflow DAG — all tasks successful](docs/dag_success.png)

---

## Tech Stack

| Component | Technology | Version |
|---|---|---|
| Orchestration | Apache Airflow | 3.1 |
| Transformation | dbt-core + dbt-spark | latest |
| Processing | Apache Spark | 4.0.1 |
| Table format | Apache Iceberg | 1.10.1 |
| Data generation | DuckDB TPC-H | latest |
| Visualisation | Plotly | latest |
| Runtime | Python | 3.13 |
| Infrastructure | Docker Compose | — |

---

## Quickstart

```bash
git clone https://github.com/joaoblasques/customer-analytics-pipeline.git
cd customer-analytics-pipeline

docker compose up -d --build
```

Navigate to **http://localhost:8080**, log in (user: `admin`, password printed in logs), and trigger the `customer_marketing_dag` DAG.

> First run: generate and load data before triggering the DAG (see [Running components individually](#running-components-individually)).

---

## Services & Ports

| Service | URL | Description |
|---|---|---|
| Airflow webserver | http://localhost:8080 | DAG management UI |
| Spark UI | http://localhost:4040 | Job monitoring (active during tasks) |
| dbt docs | http://localhost:8081 | Generated dbt documentation (run `make dbt-docs-serve` after DAG completes) |

---

## Pipeline Details

### Data Quality

50 dbt tests covering:

- `unique` + `not_null` on all primary keys
- `relationships` referential integrity across all FK joins
- Custom tests: positive order values, customer dimension completeness, wide table consistency

The `dbt_test` task runs after `dbt_run` — if any test fails, downstream tasks (`dbt_docs_gen`, `generate_dashboard`) do not execute.

### DAG Configuration

```python
schedule="@daily"
catchup=False
max_active_runs=1
retries=1
retry_delay=timedelta(minutes=5)
```

---

## Running Components Individually

All commands run inside the container:

```bash
# Open a shell
docker exec -it customer-analytics-pipeline bash

# Generate TPC-H CSV data (scaling factor 0.1 ≈ ~60k orders)
uv run python3 /home/airflow/scripts/generate_data.py --sf 0.1

# Load data into Iceberg tables
uv run python3 /home/airflow/scripts/load_data.py

# Run dbt transforms
uv run dbt run --profiles-dir /home/airflow/dbt/ --project-dir /home/airflow/dbt/

# Run data quality tests
uv run dbt test --profiles-dir /home/airflow/dbt/ --project-dir /home/airflow/dbt/

# Generate dashboard
uv run python3 /home/airflow/scripts/dashboard.py
```

Or use the Makefile shortcuts from the host:

```bash
make generate-data
make load-data
make dbt-run
make dbt-test
make dashboard
```

---

## Output

After a successful DAG run, `dashboard_plot.html` is written to `/home/airflow/` inside the container. Copy it out with:

```bash
docker cp customer-analytics-pipeline:/home/airflow/dashboard_plot.html ./dashboard_plot.html
```

Open in a browser to see two interactive charts:

1. **Top 10 customers by average order value** — primary input for sales outreach targeting
2. **Total revenue by region** — geographic breakdown showing order counts per region
