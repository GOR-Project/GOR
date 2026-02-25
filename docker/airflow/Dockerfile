FROM apache/airflow:2.10.5

USER root

RUN apt-get update && apt-get install -y \
    netcat-openbsd \
    dos2unix \
    docker.io

COPY wait-for-db-init.sh /opt/airflow/wait-for-db-init.sh
COPY create_user.sh /opt/airflow/create_user.sh

RUN dos2unix /opt/airflow/wait-for-db-init.sh \
 && dos2unix /opt/airflow/create_user.sh \
 && chmod +x /opt/airflow/wait-for-db-init.sh \
 && chmod +x /opt/airflow/create_user.sh

USER airflow

RUN pip install --no-cache-dir \
    apache-airflow-providers-postgres \
    psycopg2-binary \
    pandas \
    pyarrow \
    requests \
    hdfs
