import argparse
import duckdb
import os
import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def create_tpch_tables(scaling_factor=1):
    """
    Create TPC-H tables in DuckDB with the specified scaling factor.

    Args:
        scaling_factor (float): The scaling factor for TPC-H dataset generation.

    Returns:
        DuckDB connection with TPC-H tables loaded.
    """
    logger.info(f"Starting TPC-H table creation with scaling factor {scaling_factor}")

    conn = duckdb.connect(database=":memory:")
    conn.execute(f"CALL dbgen(sf={scaling_factor});")

    logger.info(f"TPC-H tables created with scaling factor {scaling_factor}")

    return conn


def create_tpch_dataset(conn, format, output_folder_path):
    """
    Write all TPC-H tables to individual files in the specified format.

    Args:
        conn: DuckDB connection with TPC-H tables.
        format (str): Output file format ('csv', 'parquet', or 'json').
        output_folder_path (str): Directory where files will be saved.
    """
    logger.info(
        f"Starting export of TPC-H tables to {format} format in {output_folder_path}"
    )

    os.makedirs(output_folder_path, exist_ok=True)

    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    table_names = [table[0] for table in tables]

    logger.info(f"Found {len(table_names)} tables to export")

    for table in table_names:
        output_path = os.path.join(output_folder_path, f"{table}.{format}")
        logger.info(f"Exporting {table} to {output_path}")

        if format.lower() == "csv":
            conn.execute(f"COPY {table} TO '{output_path}' (HEADER, DELIMITER ',');")
        elif format.lower() == "parquet":
            conn.execute(f"COPY {table} TO '{output_path}';")
        elif format.lower() == "json":
            conn.execute(f"COPY {table} TO '{output_path}' (FORMAT JSON);")
        else:
            raise ValueError(f"Unsupported format: {format}")

    logger.info(f"All tables exported to {format} format")


def run(scaling_factor, format, output_folder_path):
    conn = create_tpch_tables(scaling_factor)
    create_tpch_dataset(conn, format, output_folder_path)
    logger.info(
        f"TPC-H dataset (sf={scaling_factor}) generated in {output_folder_path}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate TPC-H dataset using DuckDB")
    parser.add_argument(
        "--sf",
        "--scaling-factor",
        dest="scaling_factor",
        type=float,
        default=0.1,
        help="Scaling factor for TPC-H dataset (default: 0.1)",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["csv", "parquet", "json"],
        default="csv",
        help="Output file format (default: csv)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="/home/airflow/data",
        help="Output folder path (default: /home/airflow/data)",
    )

    args = parser.parse_args()
    run(args.scaling_factor, args.format, args.output)
