# airflow/dags/pg_to_hdfs_backup.py

# citydata_history → HDFS 장기 보관 + Spark 리포트

# ======================================================
# PostgreSQL → HDFS 백업 + Spark 배치 리포트
# ======================================================
# 1. PostgreSQL citydata_history 전체 조회
# 2. Pandas DataFrame 변환
# 3.Timestamp 정규화 (Spark Parquet 호환)
# 4. Parquet 파일 생성
# 5. WebHDFS API로 HDFS 업로드
# 6. PostgreSQL history 테이블 TRUNCATE
# 7. Spark Batch Job 실행

# 👉 이건 단순 백업이 아니라 ETL + Storage Tiering

# PostgreSQL을 “영구 저장소”로 쓰지 않음
# PostgreSQL은 실시간용
# HDFS는 장기 분석용


# ======================================================
# Weekly PostgreSQL → HDFS Backup + Spark Batch Report
# ======================================================

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.docker.operators.docker import DockerOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.exceptions import AirflowSkipException
from datetime import datetime
import pandas as pd
import os
import requests
import pyarrow as pa
import pyarrow.parquet as pq

NAMENODE = "namenode"
WEBHDFS_PORT = 9870
HDFS_HISTORY_DIR = "/citydata/history"

# ======================================================
# HDFS 디렉토리 생성
# ======================================================
def hdfs_mkdir(hdfs_dir):
    url = (
        f"http://{NAMENODE}:{WEBHDFS_PORT}"
        f"/webhdfs/v1{hdfs_dir}?op=MKDIRS&user.name=hdfs"
    )
    requests.put(url)

# ======================================================
# WebHDFS 업로드
# ======================================================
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

# ======================================================
# HDFS에 Parquet 존재 여부 확인
# ======================================================
def check_hdfs_has_parquet():
    url = (
        f"http://{NAMENODE}:{WEBHDFS_PORT}"
        f"/webhdfs/v1{HDFS_HISTORY_DIR}?op=LISTSTATUS&user.name=hdfs"
    )

    res = requests.get(url)

    if res.status_code != 200:
        raise AirflowSkipException("HDFS history directory not found")

    files = res.json()["FileStatuses"]["FileStatus"]

    parquet_files = [
        f for f in files
        if f["type"] == "FILE" and f["pathSuffix"].endswith(".parquet")
    ]

    if not parquet_files:
        raise AirflowSkipException("No parquet files in HDFS. Skip Spark report.")

# ======================================================
# PostgreSQL → Parquet → HDFS
# ======================================================
def pg_to_hdfs(**context):
    date = context["ds_nodash"]
    filename = f"citydata_{date}.parquet"

    local_path = f"/tmp/{filename}"
    hdfs_path = f"{HDFS_HISTORY_DIR}/{filename}"

    hdfs_mkdir(HDFS_HISTORY_DIR)

    pg = PostgresHook(postgres_conn_id="my_postgres")
    df = pg.get_pandas_df("SELECT * FROM citydata_history")

    if df.empty:
        print("[INFO] citydata_history empty. Skip backup.")
        return

    # timestamp 컬럼 나노초 제거 (Spark Parquet 호환)
    for c in df.columns:
        if "time" in c.lower() or "date" in c.lower():
            try:
                df[c] = pd.to_datetime(df[c])
                df[c] = df[c].dt.floor("ms")
            except Exception:
                pass

    table = pa.Table.from_pandas(
        df,
        preserve_index=False,
        safe=True
    )

    pq.write_table(
        table,
        local_path,
        coerce_timestamps="ms",
        allow_truncated_timestamps=True
    )

    upload_to_hdfs(local_path, hdfs_path)

    # PostgreSQL 정리
    pg.run("TRUNCATE TABLE citydata_history;")

    if os.path.exists(local_path):
        os.remove(local_path)

# ======================================================
# DAG 정의
# ======================================================
with DAG(
    dag_id="pg_to_hdfs_weekly_backup",
    schedule_interval="0 0 * * 1",  # 매주 월요일 00:00
    start_date=datetime(2025, 1, 1),
    catchup=False,
) as dag:

    backup_task = PythonOperator(
        task_id="pg_to_hdfs_backup",
        python_callable=pg_to_hdfs,
    )

    check_hdfs_task = PythonOperator(
        task_id="check_hdfs_parquet",
        python_callable=check_hdfs_has_parquet,
    )

    spark_report_task = DockerOperator(
        task_id="spark_report",
        image="de-project-spark-report:latest",
        network_mode="de-project_flink-net",
        command=(
            "/opt/spark/bin/spark-submit "
            "--conf spark.hadoop.dfs.client.use.datanode.hostname=true "
            "--conf spark.hadoop.mapreduce.fileoutputcommitter.algorithm.version=2 "
            "/app/jobs/avg_population_report.py"
        ),
        environment={
            "HADOOP_USER_NAME": "hdfs"
        },

        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        force_pull=False,
        mount_tmp_dir=False,
    )


    backup_task >> check_hdfs_task >> spark_report_task
