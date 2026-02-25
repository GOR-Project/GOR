#!/usr/bin/env bash

echo "🔥 wait-for-db-init.sh STARTED"

set -e

# ==================================================
# 1️⃣ Airflow binary 위치 탐색
#    - 공식 apache/airflow 이미지 기준
#    - PATH에 없으면 즉시 실패
# ==================================================
AIRFLOW_BIN="$(command -v airflow || true)"

echo "DEBUG: PATH=$PATH"
echo "DEBUG: AIRFLOW_BIN=$AIRFLOW_BIN"

if [ -z "$AIRFLOW_BIN" ]; then
  echo "❌ airflow command not found in PATH"
  exit 1
fi

# ==================================================
# 2️⃣ PostgreSQL 서비스 대기
# ==================================================
DB_HOST=postgres
DB_PORT=5432

echo "Waiting for PostgreSQL service at $DB_HOST:$DB_PORT to be ready..."

i=0
while ! nc -z "$DB_HOST" "$DB_PORT"; do
  i=$((i+1))
  if [ "$i" -ge 20 ]; then
    echo "❌ PostgreSQL service is not available after 20 attempts. Exiting."
    exit 1
  fi
  echo "Attempt $i: DB is unavailable - sleeping"
  sleep 2
done

echo "✅ PostgreSQL service is available."

# ==================================================
# 3️⃣ Airflow DB 초기화 / 마이그레이션
# ==================================================
echo "Running airflow db migrate..."
"$AIRFLOW_BIN" db migrate

# ==================================================
# 4️⃣ Admin 계정 및 Connection 생성
#    - 이미 존재해도 실패하지 않도록 || true
# ==================================================
echo "Running create_user.sh..."
/opt/airflow/create_user.sh || true

# ==================================================
# 5️⃣ 모든 DAG 자동 unpause
#    - Airflow 2.10+ 호환 방식
# ==================================================
echo "🚀 Unpausing all DAGs..."
"$AIRFLOW_BIN" dags unpause --treat-dag-id-as-regex ".*" --yes

# ==================================================
# 6️⃣ Airflow Scheduler + Webserver 실행
# ==================================================
echo "Starting Airflow scheduler and webserver..."
"$AIRFLOW_BIN" scheduler &
exec "$AIRFLOW_BIN" webserver
