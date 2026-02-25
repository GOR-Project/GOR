# airflow/dags/prediction_error_stats_dag.py

# 오래된 prediction_error_event → HDFS로 이동

# ======================================================
# Spark 배치 (매 정시): 예측 오차 통계 → PostgreSQL
# ======================================================

# 매 정시 Spark Job 실행
# 예측 인구 vs 실제 인구 오차 통계 계산
# 결과를 PostgreSQL에 저장

from airflow import DAG
from airflow.providers.docker.operators.docker import DockerOperator
from datetime import datetime, timedelta

default_args = {
    "owner": "airflow",
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="prediction_error_stats_hourly",
    default_args=default_args,
    description="Spark batch (hourly): prediction error stats -> Postgres",
    start_date=datetime(2025, 12, 1),
    catchup=False,
    schedule_interval="0 * * * *",  # 매 정시 1회
    tags=["spark", "report", "postgres"],
) as dag:

    run_prediction_error_stats = DockerOperator(
        task_id="run_prediction_error_stats",
        image="de-project-spark-report:latest",
        network_mode="de-project_flink-net",
        command=(
            "/opt/spark/bin/spark-submit "
            "--conf spark.hadoop.dfs.client.use.datanode.hostname=true "
            "--conf spark.hadoop.mapreduce.fileoutputcommitter.algorithm.version=2 "
            "/app/jobs/prediction_error_stats.py"
        ),
        environment={
            "HADOOP_USER_NAME": "hdfs"
        },
        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        mount_tmp_dir=False,
    )

    run_prediction_error_stats
