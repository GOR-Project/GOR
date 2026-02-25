#!/usr/bin/env bash
set -e

AIRFLOW_CMD="$(command -v airflow || true)"

echo "DEBUG: AIRFLOW_CMD=$AIRFLOW_CMD"

if [ -z "$AIRFLOW_CMD" ]; then
  echo "❌ airflow command not found"
  exit 1
fi

echo "▶ Creating Airflow admin user..."
$AIRFLOW_CMD users create \
  --username admin \
  --password admin \
  --firstname Admin \
  --lastname User \
  --role Admin \
  --email admin@example.com || true

echo "▶ Creating PostgreSQL connection..."
$AIRFLOW_CMD connections add my_postgres \
  --conn-type postgres \
  --conn-host postgres \
  --conn-login myuser \
  --conn-password mypassword \
  --conn-schema citydata \
  --conn-port 5432 || true

echo "▶ Creating HDFS connection..."
$AIRFLOW_CMD connections add hdfs_default \
  --conn-type generic \
  --conn-host namenode \
  --conn-port 9870 \
  --conn-extra '{"use_webhdfs": true}' || true
