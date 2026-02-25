# spark-report/jobs/avg_population_report.py

# HDFS에 쌓인 citydata → 공원별 평균 혼잡도 → HDFS + Elasticsearch

from pyspark.sql import SparkSession
from pyspark.sql.functions import avg, col
from pyspark.sql.types import DoubleType, TimestampType

# =========================
# Spark Session
# =========================
spark = (
    SparkSession.builder
    .appName("CityDataBatchReport")
    .config("spark.sql.parquet.binaryAsString", "true")
    .config("spark.sql.parquet.int96AsTimestamp", "true")
    .getOrCreate()
)

# =========================
# Read Parquet from HDFS
# =========================
df = spark.read.parquet(
    "hdfs://namenode:9000/citydata/history/"
)

# =========================
# 컬럼 타입 보정
# =========================
df = df.withColumn(
    "live_population_max",
    col("live_population_max").cast(DoubleType())
)

# timestamp 컬럼 있으면 명시적으로 처리
TIMESTAMP_COLUMNS = ["created_at", "collected_at"]

for c in TIMESTAMP_COLUMNS:
    if c in df.columns:
        df = df.withColumn(c, col(c).cast(TimestampType()))

# =========================
# Aggregation
# =========================
report = (
    df.groupBy("place_name")
      .agg(avg("live_population_max").alias("avg_population"))
      .orderBy(col("avg_population").desc())
)

# =========================
# Save result to HDFS (배치 리포트)
# =========================
report.write \
    .mode("overwrite") \
    .parquet("hdfs://namenode:9000/report/avg_population_by_park")

# =========================
# Save result to Elasticsearch
# (index 자동 생성)
# =========================
report.write \
    .format("org.elasticsearch.spark.sql") \
    .option("es.nodes", "elasticsearch") \
    .option("es.port", "9200") \
    .option("es.resource", "report_avg_population") \
    .option("es.nodes.wan.only", "true") \
    .option("es.index.auto.create", "true") \
    .mode("overwrite") \
    .save()

spark.stop()
