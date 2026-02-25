# airflow/dags/air_quality_collect_hourly.py

# 매 시간 서울시 대기질 수집 DAG

from airflow import DAG
from airflow.providers.docker.operators.docker import DockerOperator
from datetime import datetime, timedelta
import os

default_args = {
    "owner": "airflow",
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}

with DAG(
    dag_id="air_quality_collect_hourly",
    description="Collect Seoul air quality hourly and store in Django DB",
    default_args=default_args,
    start_date=datetime(2025, 12, 1),
    schedule_interval="5 * * * *",  # 매 시각 05분
    catchup=False,
    tags=["airquality", "django", "hourly"],
) as dag:


    collect_air_quality = DockerOperator(
        task_id="collect_air_quality",
        image="de-project-backend:latest",

        entrypoint="python manage.py collect_air_quality",
        command=[],

        network_mode="de-project_flink-net",

        environment={
            "DB_NAME": "citydata",
            "DB_USER": "myuser",
            "DB_PASSWORD": "mypassword",
            "DB_HOST": "postgres",
            "DB_PORT": "5432",
            "OPENAI_API_KEY" : "S14P02BD05-86efe9d3-0ae8-4375-9ea5-6d4f650ab3e7",
            "AIR_KEY": "736541467a746d6434304250746f71"
        },

        auto_remove="success",
        docker_url="unix://var/run/docker.sock",
        force_pull=False,
        mount_tmp_dir=False,
    )

    collect_air_quality
