# airflow/dags/pg_to_hdfs_prediction_error.py

# 예측 인구 vs 실제 인구 오차 -> 시간대별 통계 생성

# ======================================================
# PostgreSQL → HDFS Backup (prediction_error_event)
# ======================================================
# - 예측 오차 이벤트 장기 보관
# - PostgreSQL에는 최근 N일만 유지
# ======================================================

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.exceptions import AirflowSkipException
from datetime import datetime
import pandas as pd
import os
import requests
import pyarrow as pa
import pyarrow.parquet as pq

# =========================
# HDFS 설정
# =========================
NAMENODE = "namenode"
WEBHDFS_PORT = 9870
HDFS_BASE_DIR = "/citydata/prediction_error"

# PostgreSQL 보존 기간
POSTGRES_KEEP_DAYS = 30

# =========================
# HDFS 디렉토리 생성
# =========================
def hdfs_mkdir(hdfs_dir):
    url = (
        f"http://{NAMENODE}:{WEBHDFS_PORT}"
        f"/webhdfs/v1{hdfs_dir}?op=MKDIRS&user.name=hdfs"
    )
    requests.put(url)

# =========================
# WebHDFS 업로드
# =========================
def upload_to_hdfs(local_path, hdfs_path):
    create_url = (
        f"http://{NAMENODE}:{WEBHDFS_PORT}"
        f"/webhdfs/v1{hdfs_path}?op=CREATE&overwrite=true&user.name=hdfs"
    )

    res = requests.put(create_url, allow_redirects=False)
    upload_url = res.headers.get("Location")

    if not upload_url:
        raise RuntimeError("HDFS redirect URL not found")

    with open(local_path, "rb") as f:
        requests.put(upload_url, data=f)

# =========================
# PostgreSQL → HDFS
# =========================
def backup_prediction_error(**context):
    ds = context["ds"]  # YYYY-MM-DD
    filename = f"prediction_error_{ds}.parquet"

    local_path = f"/tmp/{filename}"
    hdfs_dir = f"{HDFS_BASE_DIR}/dt={ds}"
    hdfs_path = f"{hdfs_dir}/{filename}"

    hdfs_mkdir(hdfs_dir)

    pg = PostgresHook(postgres_conn_id="my_postgres")

    df = pg.get_pandas_df("""
        SELECT *
        FROM prediction_error_event
        WHERE base_time < now() - interval '%s days'
    """ % POSTGRES_KEEP_DAYS)

    if df.empty:
        # print("[INFO] No old prediction_error_event data to backup.")
        raise AirflowSkipException("No data to backup")

    # timestamp 컬럼 정규화
    for c in df.columns:
        if "time" in c.lower() or "date" in c.lower():
            try:
                df[c] = pd.to_datetime(df[c]).dt.floor("ms")
            except Exception:
                pass

    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(
        table,
        local_path,
        coerce_timestamps="ms",
        allow_truncated_timestamps=True
    )

    upload_to_hdfs(local_path, hdfs_path)

    # PostgreSQL 정리 (백업한 것만 삭제)
    pg.run("""
        DELETE FROM prediction_error_event
        WHERE base_time < now() - interval '%s days'
    """ % POSTGRES_KEEP_DAYS)

    os.remove(local_path)

# =========================
# DAG 정의
# =========================
with DAG(
    dag_id="pg_to_hdfs_prediction_error",
    schedule_interval="0 1 * * 1",  # 매주 월요일 01:00
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["hdfs", "backup", "prediction"],
) as dag:

    backup_task = PythonOperator(
        task_id="backup_prediction_error_event",
        python_callable=backup_prediction_error,
    )

    backup_task
