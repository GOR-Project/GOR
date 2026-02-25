FROM apache/spark:3.5.1

WORKDIR /app
USER root

ENV JAVA_HOME=/opt/java/openjdk

# =========================
# Python dependencies
# =========================
RUN pip install --no-cache-dir \
    pandas \
    pyarrow \
    fastparquet \
    "elasticsearch>=8.12.0,<9"

# =========================
# Spark JARs
# =========================
RUN mkdir -p /opt/spark/jars && \
    curl -L -o /opt/spark/jars/postgresql.jar \
    https://jdbc.postgresql.org/download/postgresql-42.7.3.jar && \
    curl -L -o /opt/spark/jars/elasticsearch-spark-30_2.12-8.12.0.jar \
    https://repo1.maven.org/maven2/org/elasticsearch/elasticsearch-spark-30_2.12/8.12.0/elasticsearch-spark-30_2.12-8.12.0.jar

# =========================
# Spark Jobs
# =========================
COPY jobs /app/jobs

CMD ["sleep", "infinity"]
