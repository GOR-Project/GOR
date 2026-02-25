# airflow/dags/recommend_top_report_dag.py

# 추천 로그 기반 Top 공원 집계 → Elasticsearch

# 추천 Top 공원 집계 DAG
# 1. 30분 주기 Spark 실행
# 2. 추천 로그 기반 Top 공원 집계
# 3. Elasticsearch에 결과 저장

# 👉 이 DAG 덕분에:
# Django는 무거운 집계 연산을 하지 않음
# API는 ES 조회만 수행


from airflow import DAG
from airflow.providers.docker.operators.docker import DockerOperator
from datetime import datetime, timedelta

default_args = {
    "owner": "airflow",
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="recommend_top_report",
    default_args=default_args,
    description="Spark batch: Top3 recommended parks -> HDFS + Elasticsearch",
    start_date=datetime(2025, 12, 1),
    catchup=False,
    schedule_interval="*/30 * * * *",
    tags=["spark", "report", "elasticsearch", "hdfs"],
) as dag:

    run_recommend_top_report = DockerOperator(
        task_id="run_recommend_top_report",
        image="de-project-spark-report:latest",
        network_mode="de-project_flink-net",
        command=(
            "/opt/spark/bin/spark-submit "
            "--conf spark.hadoop.dfs.client.use.datanode.hostname=true "
            "--conf spark.hadoop.mapreduce.fileoutputcommitter.algorithm.version=2 "
            "/app/jobs/recommend_top_report.py "
            "--es-index hangang-recommend"
        ),
        environment={
            "HADOOP_USER_NAME": "hdfs"
        },
        
        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        mount_tmp_dir=False,
    )

    run_recommend_top_report
