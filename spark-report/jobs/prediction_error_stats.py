# spark-report/jobs/prediction_error_stats.py

# 예측 vs 실제 비교 → 이벤트 생성 → 통계 테이블 갱신

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, to_timestamp, lit, abs as ps_abs, dayofweek, hour, unix_timestamp
)
from pyspark.sql.functions import expr
import os

# =========================
# 설정
# =========================
JDBC_URL = "jdbc:postgresql://postgres:5432/citydata"
JDBC_PROPS = {
    "user": "myuser",
    "password": "mypassword",
    "driver": "org.postgresql.Driver",
}

HISTORY_TABLE = "citydata_history"
EVENT_TABLE = "prediction_error_event"
STATS_TABLE = "prediction_error_stats_hourly"

# 시간 문자열 포맷 (당신 쿼리 결과 기준)
TIME_FMT = "yyyy-MM-dd HH:mm"

# 새 이벤트 생성 범위: 최근 6시간(중복/재실행 방지 용이)
# - producer가 30분 주기이므로 6시간이면 충분히 안전
NEW_EVENT_LOOKBACK_HOURS = 6

# 통계 집계 범위: 최근 30일 (원하면 7로 줄여도 됨)
STATS_LOOKBACK_DAYS = 30


def main():
    spark = (
        SparkSession.builder
        .appName("prediction-error-stats-hourly")
        .config("spark.jars", "/opt/jars/postgresql.jar")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    # -------------------------
    # 1) citydata_history 로드
    # -------------------------
    hist = spark.read.jdbc(
        url=JDBC_URL,
        table=HISTORY_TABLE,
        properties=JDBC_PROPS,
    )

    # TEXT -> TIMESTAMP 파싱
    hist_ts = (
        hist
        .withColumn("live_time_ts", to_timestamp(col("live_population_time"), TIME_FMT))
        .withColumn("fcst1_time_ts", to_timestamp(col("fcst1_time"), TIME_FMT))
        .withColumn("fcst2_time_ts", to_timestamp(col("fcst2_time"), TIME_FMT))
        .withColumn("live_min_d", col("live_population_min").cast("double"))
        .withColumn("live_max_d", col("live_population_max").cast("double"))
        .withColumn("fcst1_min_d", col("fcst1_population_min").cast("double"))
        .withColumn("fcst1_max_d", col("fcst1_population_max").cast("double"))
        .withColumn("fcst2_min_d", col("fcst2_population_min").cast("double"))
        .withColumn("fcst2_max_d", col("fcst2_population_max").cast("double"))
    )

    # 조인에 필요한 최소 조건 필터
    hist_ts = hist_ts.filter(col("place_name").isNotNull() & col("live_time_ts").isNotNull())

    # 예측 기준 행 A: (base_time = live_time_ts)에서 fcst1/2를 가진 행
    pred_base = (
        hist_ts
        .filter(col("fcst1_time_ts").isNotNull() | col("fcst2_time_ts").isNotNull())
        .withColumnRenamed("live_time_ts", "base_time_ts")
    )

    # 실제 행 B: (actual_time = live_time_ts)에서 live_min/max가 있는 행
    actual = (
        hist_ts
        .filter(col("live_min_d").isNotNull() & col("live_max_d").isNotNull())
        .select(
            col("place_name").alias("a_place_name"),
            col("live_time_ts").alias("actual_time_ts"),
            ((col("live_min_d") + col("live_max_d")) / 2.0).alias("actual_population"),
        )
    )

    # -------------------------
    # 2) 최근 N시간 base_time만 대상으로 신규 이벤트 생성
    # -------------------------
    pred_recent = pred_base.filter(
        col("base_time_ts") >= expr(f"current_timestamp() - INTERVAL {NEW_EVENT_LOOKBACK_HOURS} HOURS")
    )

    # 2-1) horizon=1 이벤트
    pred1 = (
        pred_recent
        .filter(col("fcst1_time_ts").isNotNull() & col("fcst1_min_d").isNotNull() & col("fcst1_max_d").isNotNull())
        .select(
            col("place_name").alias("place_name"),
            col("base_time_ts").alias("base_time"),
            col("fcst1_time_ts").alias("target_time"),
            lit(1).alias("horizon"),
            ((col("fcst1_min_d") + col("fcst1_max_d")) / 2.0).alias("predicted_population"),
        )
    )

    ev1 = (
        pred1.join(
            actual,
            (pred1.place_name == actual.a_place_name) &
            (ps_abs(unix_timestamp(pred1.target_time) - unix_timestamp(actual.actual_time_ts)) <= 1800),
            "inner",
        )
        .drop("a_place_name", "actual_time_ts")
        .withColumn("actual_population", col("actual_population"))
    )

    # 2-2) horizon=2 이벤트
    pred2 = (
        pred_recent
        .filter(col("fcst2_time_ts").isNotNull() & col("fcst2_min_d").isNotNull() & col("fcst2_max_d").isNotNull())
        .select(
            col("place_name").alias("place_name"),
            col("base_time_ts").alias("base_time"),
            col("fcst2_time_ts").alias("target_time"),
            lit(2).alias("horizon"),
            ((col("fcst2_min_d") + col("fcst2_max_d")) / 2.0).alias("predicted_population"),
        )
    )

    ev2 = (
        pred2.join(
            actual,
            (pred2.place_name == actual.a_place_name) &
            (ps_abs(unix_timestamp(pred2.target_time) - unix_timestamp(actual.actual_time_ts)) <= 1800),
            "inner",
        )
        .drop("a_place_name", "actual_time_ts")
        .withColumn("actual_population", col("actual_population"))
    )

    events_new = ev1.unionByName(ev2)

    # error_rate 계산 (actual 0 방어)
    events_new = (
        events_new
        .filter(col("actual_population").isNotNull() & (col("actual_population") > 0))
        .withColumn("error_rate", ps_abs(col("predicted_population") - col("actual_population")) / col("actual_population"))
        .withColumn("weekday", dayofweek(col("base_time")))
        .withColumn("base_hour", hour(col("base_time")))
        .select(
            "place_name", "base_time", "target_time", "horizon",
            "predicted_population", "actual_population", "error_rate",
            "weekday", "base_hour"
        )
        .dropDuplicates(["place_name", "base_time", "horizon"])  # 동일 base_time/horizon 중복 방지
    )

    # -------------------------
    # 3) 중복 삽입 방지: 기존 이벤트 키와 anti-join
    #    - 유니크 인덱스가 있어도 JDBC append는 충돌 시 job이 실패할 수 있음
    # -------------------------
    try:
        existing_keys = (
            spark.read.jdbc(url=JDBC_URL, table=EVENT_TABLE, properties=JDBC_PROPS)
            .select("place_name", "base_time", "horizon")
            .filter(col("base_time") >= expr(f"current_timestamp() - INTERVAL {NEW_EVENT_LOOKBACK_HOURS} HOURS"))
            .dropDuplicates(["place_name", "base_time", "horizon"])
        )

        events_to_insert = events_new.join(
            existing_keys,
            on=["place_name", "base_time", "horizon"],
            how="left_anti",
        )
    except Exception:
        # 테이블이 비었거나 초기 상황 등
        events_to_insert = events_new

    # -------------------------
    # 4) 신규 이벤트 적재 (append)
    # -------------------------
    if events_to_insert.rdd.isEmpty():
        print("ℹ️ No new events to insert.")
    else:
        (events_to_insert.write
            .mode("append")
            .jdbc(url=JDBC_URL, table=EVENT_TABLE, properties=JDBC_PROPS)
        )
        print("✅ Inserted new prediction error events:", events_to_insert.count())

    # -------------------------
    # 5) 통계 집계 갱신 (최근 STATS_LOOKBACK_DAYS일)
    #    - 행 수가 작으므로 매번 전체 truncate & rewrite가 가장 안정
    # -------------------------
    events_all = spark.read.jdbc(url=JDBC_URL, table=EVENT_TABLE, properties=JDBC_PROPS)

    events_recent = events_all.filter(
        col("base_time") >= expr(f"current_timestamp() - INTERVAL {STATS_LOOKBACK_DAYS} DAYS")
    )

    stats = (
        events_recent
        .groupBy("place_name", "weekday", "base_hour", "horizon")
        .agg(
            expr("avg(error_rate)").alias("avg_error_rate"),
            expr("count(*)").alias("sample_count"),
        )
        .select("place_name", "weekday", "base_hour", "horizon", "avg_error_rate", "sample_count")
    )

    # overwrite + truncate (PK 유지, 내용만 갱신)
    (stats.write
        .mode("overwrite")
        .option("truncate", "true")
        .jdbc(url=JDBC_URL, table=STATS_TABLE, properties=JDBC_PROPS)
    )

    print("✅ Updated prediction_error_stats_hourly rows:", stats.count())
    spark.stop()


if __name__ == "__main__":
    main()
