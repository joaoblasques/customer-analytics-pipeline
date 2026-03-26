#!/bin/bash
set -e

source /home/airflow/.venv/bin/activate

exec airflow standalone
