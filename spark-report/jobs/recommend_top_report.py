# spark-report/jobs/recommend_top_report.py

# 추천 로그 기반 Top3 공원 → HDFS + Elasticsearch

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, avg
from elasticsearch import Elasticsearch

import argparse
import os

parser = argparse.ArgumentParser()
parser.add_argument("--es-index", required=True)
args, unknown = parser.parse_known_args()

ES_INDEX = args.es_index
print("ES_INDEX =", ES_INDEX)


# =========================
# 설정
# =========================
JDBC_URL = "jdbc:postgresql://postgres:5432/citydata"
JDBC_PROPS = {
    "user": "myuser",
    "password": "mypassword",
    "driver": "org.postgresql.Driver",
}

ES_URL = "http://elasticsearch:9200"
# ES_INDEX = "report_recommend_top"

HDFS_NAMENODE = "hdfs://namenode:9000"
HDFS_OUT_PATH = f"{HDFS_NAMENODE}/reports/recommend_top"

# =========================
# Spark Session
# =========================
spark = (
    SparkSession.builder
    .appName("recommend-report")
    .config("spark.jars", "/opt/jars/postgresql.jar")
    .config("spark.hadoop.fs.defaultFS", HDFS_NAMENODE)
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

# =========================
# PostgreSQL 로드
# =========================
reco = spark.read.jdbc(
    url=JDBC_URL,
    table="hangang_userrecommendlog",
    properties=JDBC_PROPS,
)

view = spark.read.jdbc(
    url=JDBC_URL,
    table="hangang_parkviewlog",
    properties=JDBC_PROPS,
)

park = spark.read.jdbc(
    url=JDBC_URL,
    table="hangang_park",
    properties=JDBC_PROPS,
).select(
    col("id").alias("park_id"),
    col("name").alias("park_name"),
    col("image_url"),
)

# =========================
# 추천 → 클릭 조인
# =========================
joined = reco.join(
    view,
    (reco.user_id == view.user_id) &
    (reco.park_id == view.park_id),
    "left",
)

# =========================
# 집계
# =========================
agg = (
    joined.groupBy(reco.park_id.alias("park_id"))
    .agg(
        count("*").alias("recommend_count"),
        count(view.id).alias("click_count"),
        avg(reco.score).alias("avg_score"),
    )
    .withColumn("ctr", col("click_count") / col("recommend_count"))
)

report = agg.join(park, on="park_id", how="inner")
top3 = report.orderBy(col("recommend_count").desc()).limit(3)

# =========================
# HDFS 저장
# =========================
top3.write.mode("overwrite").parquet(HDFS_OUT_PATH)

# =========================
# Elasticsearch 적재
# =========================
es = Elasticsearch(ES_URL)

if es.indices.exists(index=ES_INDEX):
    es.indices.delete(index=ES_INDEX)

es.indices.create(
    index=ES_INDEX,
    body={
        "mappings": {
            "properties": {
                "park_id": {"type": "integer"},
                "park_name": {"type": "keyword"},
                "image_url": {"type": "keyword"},
                "recommend_count": {"type": "integer"},
                "click_count": {"type": "integer"},
                "avg_score": {"type": "float"},
                "ctr": {"type": "float"},
            }
        }
    }
)

for r in top3.collect():
    es.index(
        index=ES_INDEX,
        document={
            "park_id": int(r.park_id),
            "park_name": r.park_name,
            "image_url": r.image_url,
            "recommend_count": int(r.recommend_count),
            "click_count": int(r.click_count),
            "avg_score": float(r.avg_score or 0),
            "ctr": float(r.ctr or 0),
        },
    )

print("✅ TOP3 recommend report saved to HDFS + indexed to Elasticsearch")
spark.stop()
