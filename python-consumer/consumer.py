# python-consumer/consumer.py

# ---------------------------------------------------------
# DB Consumer
# - Kafka 'citydata-clean' 메시지를 PostgreSQL에 저장
# - 최신 상태: citydata_processed (place_name 기준 UPSERT)
# - 히스토리: citydata_history (매번 INSERT, created_at 기록)
# - Docker에서 실행됨
# ---------------------------------------------------------

from kafka import KafkaConsumer, KafkaProducer
import psycopg2
import json
import time

KAFKA_BOOTSTRAP = "kafka:29092"
KAFKA_TOPIC = "citydata-clean"

DB = {
    "host": "postgres",
    "dbname": "citydata",
    "user": "myuser",
    "password": "mypassword",
}

# ---------------------------------------------------------
# 1) 최신 상태 테이블 (기존 citydata_processed)
# ---------------------------------------------------------
CREATE_PROCESSED_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS citydata_processed (
    place_name TEXT PRIMARY KEY,
    live_congestion_level TEXT,
    
    live_population_min TEXT,
    live_population_max TEXT,
    live_population_time TEXT,
    fcst1_time TEXT,
    fcst1_congestion_level TEXT,
    fcst1_population_min TEXT,
    fcst1_population_max TEXT,
    fcst2_time TEXT,
    fcst2_congestion_level TEXT,
    fcst2_population_min TEXT,
    fcst2_population_max TEXT,
    road_traffic_index TEXT,
    road_traffic_time TEXT,
    temperature TEXT,
    sensible_temp TEXT,
    precipitation TEXT,
    sunrise TEXT,
    sunset TEXT,
    weather_time TEXT
);
"""

UPSERT_SQL = """
INSERT INTO citydata_processed (
    place_name,
    live_congestion_level,
    
    live_population_min,
    live_population_max,
    live_population_time,
    fcst1_time,
    fcst1_congestion_level,
    fcst1_population_min,
    fcst1_population_max,
    fcst2_time,
    fcst2_congestion_level,
    fcst2_population_min,
    fcst2_population_max,
    road_traffic_index,
    road_traffic_time,
    temperature,
    sensible_temp,
    precipitation,
    sunrise,
    sunset,
    weather_time
) VALUES (
    %(place_name)s,
    %(live_congestion_level)s,
    
    %(live_population_min)s,
    %(live_population_max)s,
    %(live_population_time)s,
    %(fcst1_time)s,
    %(fcst1_congestion_level)s,
    %(fcst1_population_min)s,
    %(fcst1_population_max)s,
    %(fcst2_time)s,
    %(fcst2_congestion_level)s,
    %(fcst2_population_min)s,
    %(fcst2_population_max)s,
    %(road_traffic_index)s,
    %(road_traffic_time)s,
    %(temperature)s,
    %(sensible_temp)s,
    %(precipitation)s,
    %(sunrise)s,
    %(sunset)s,
    %(weather_time)s
)
ON CONFLICT (place_name) DO UPDATE SET
    live_congestion_level = EXCLUDED.live_congestion_level,
    
    live_population_min = EXCLUDED.live_population_min,
    live_population_max = EXCLUDED.live_population_max,
    live_population_time = EXCLUDED.live_population_time,
    fcst1_time = EXCLUDED.fcst1_time,
    fcst1_congestion_level = EXCLUDED.fcst1_congestion_level,
    fcst1_population_min = EXCLUDED.fcst1_population_min,
    fcst1_population_max = EXCLUDED.fcst1_population_max,
    fcst2_time = EXCLUDED.fcst2_time,
    fcst2_congestion_level = EXCLUDED.fcst2_congestion_level,
    fcst2_population_min = EXCLUDED.fcst2_population_min,
    fcst2_population_max = EXCLUDED.fcst2_population_max,
    road_traffic_index = EXCLUDED.road_traffic_index,
    road_traffic_time = EXCLUDED.road_traffic_time,
    temperature = EXCLUDED.temperature,
    sensible_temp = EXCLUDED.sensible_temp,
    precipitation = EXCLUDED.precipitation,
    sunrise = EXCLUDED.sunrise,
    sunset = EXCLUDED.sunset,
    weather_time = EXCLUDED.weather_time;
"""

# ---------------------------------------------------------
# 2) 히스토리 테이블 (새로 추가: citydata_history)
#    - 모든 스냅샷 누적 저장
# ---------------------------------------------------------
CREATE_HISTORY_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS citydata_history (
    id SERIAL PRIMARY KEY,
    place_name TEXT,
    live_congestion_level TEXT,
    
    live_population_min TEXT,
    live_population_max TEXT,
    live_population_time TEXT,
    fcst1_time TEXT,
    fcst1_congestion_level TEXT,
    fcst1_population_min TEXT,
    fcst1_population_max TEXT,
    fcst2_time TEXT,
    fcst2_congestion_level TEXT,
    fcst2_population_min TEXT,
    fcst2_population_max TEXT,
    road_traffic_index TEXT,
    road_traffic_time TEXT,
    temperature TEXT,
    sensible_temp TEXT,
    precipitation TEXT,
    sunrise TEXT,
    sunset TEXT,
    weather_time TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
"""

INSERT_HISTORY_SQL = """
INSERT INTO citydata_history (
    place_name,
    live_congestion_level,
    
    live_population_min,
    live_population_max,
    live_population_time,
    fcst1_time,
    fcst1_congestion_level,
    fcst1_population_min,
    fcst1_population_max,
    fcst2_time,
    fcst2_congestion_level,
    fcst2_population_min,
    fcst2_population_max,
    road_traffic_index,
    road_traffic_time,
    temperature,
    sensible_temp,
    precipitation,
    sunrise,
    sunset,
    weather_time
) VALUES (
    %(place_name)s,
    %(live_congestion_level)s,
    
    %(live_population_min)s,
    %(live_population_max)s,
    %(live_population_time)s,
    %(fcst1_time)s,
    %(fcst1_congestion_level)s,
    %(fcst1_population_min)s,
    %(fcst1_population_max)s,
    %(fcst2_time)s,
    %(fcst2_congestion_level)s,
    %(fcst2_population_min)s,
    %(fcst2_population_max)s,
    %(road_traffic_index)s,
    %(road_traffic_time)s,
    %(temperature)s,
    %(sensible_temp)s,
    %(precipitation)s,
    %(sunrise)s,
    %(sunset)s,
    %(weather_time)s
);
"""

# ---------------------------------------------------------
# 3) 예측 오차 이벤트 테이블
# ---------------------------------------------------------
CREATE_PRED_ERROR_EVENT_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS prediction_error_event (
    id SERIAL PRIMARY KEY,
    place_name TEXT NOT NULL,
    base_time TIMESTAMP NOT NULL,
    target_time TIMESTAMP NOT NULL,
    horizon INT NOT NULL,  -- 1 or 2
    predicted_population DOUBLE PRECISION NOT NULL,
    actual_population DOUBLE PRECISION NOT NULL,
    error_rate DOUBLE PRECISION NOT NULL,
    weekday INT NOT NULL,     -- Spark dayofweek: 1=일요일 ... 7=토요일
    base_hour INT NOT NULL,   -- 0~23
    created_at TIMESTAMP DEFAULT NOW()
);
"""

# 중복 방지용 유니크 인덱스(중요)
# - 같은 base_time에서 같은 horizon의 평가 결과는 1번만 존재하도록
CREATE_PRED_ERROR_EVENT_UNIQUE_INDEX_SQL = """
CREATE UNIQUE INDEX IF NOT EXISTS ux_pred_error_event
ON prediction_error_event (place_name, base_time, horizon);
"""

# ---------------------------------------------------------
# 4) 평균 오차 집계 테이블
# ---------------------------------------------------------
CREATE_PRED_ERROR_STATS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS prediction_error_stats_hourly (
    weekday INT NOT NULL,
    base_hour INT NOT NULL,
    horizon INT NOT NULL,
    avg_error_rate DOUBLE PRECISION NOT NULL,
    sample_count INT NOT NULL,
    updated_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (weekday, base_hour, horizon)
);
"""


# ------------------------------
# Kafka 준비 대기
# ------------------------------
def wait_for_kafka():
    while True:
        try:
            producer = KafkaProducer(bootstrap_servers=[KAFKA_BOOTSTRAP])
            producer.close()
            print("✔ Kafka connected")
            return
        except Exception as e:
            print("⏳ Waiting for Kafka...", e)
            time.sleep(1)


# ------------------------------
# PostgreSQL 연결 대기
# ------------------------------
def connect():
    while True:
        try:
            conn = psycopg2.connect(**DB)
            print("✔ PostgreSQL connected")
            return conn
        except Exception as e:
            print("⏳ Waiting for PostgreSQL...", e)
            time.sleep(1)


def main():
    # DB 연결 & 테이블 생성
    conn = connect()
    cur = conn.cursor()
    cur.execute(CREATE_PROCESSED_TABLE_SQL)
    cur.execute(CREATE_HISTORY_TABLE_SQL)

    cur.execute(CREATE_PRED_ERROR_EVENT_TABLE_SQL)
    cur.execute(CREATE_PRED_ERROR_EVENT_UNIQUE_INDEX_SQL)
    cur.execute(CREATE_PRED_ERROR_STATS_TABLE_SQL)
    
    conn.commit()
    print("✔ Tables ensured (citydata_processed, citydata_history, prediction_error_event, prediction_error_stats_hourly)")

    # Kafka 준비될 때까지 대기
    wait_for_kafka()

    # Kafka Consumer 시작
    consumer = KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=[KAFKA_BOOTSTRAP],
        value_deserializer=lambda x: json.loads(x.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id="postgres-consumer-v3",
        enable_auto_commit=True,
    )

    print("📥 Clean Consumer Listening...")

    for msg in consumer:
        data = msg.value

        try:
            # 1) 히스토리 누적 저장
            cur.execute(INSERT_HISTORY_SQL, data)
            # 2) 최신 상태 업데이트 (UPSERT)
            cur.execute(UPSERT_SQL, data)

            conn.commit()
            print(f"✔ INSERT+UPSERT: {data.get('place_name')}")

        except Exception as e:
            # 한 메시지에서 에러 나도 전체 컨슈머가 죽지 않도록 예외 처리
            conn.rollback()
            print(f"❌ DB Error for message {data}: {e}")


if __name__ == "__main__":
    main()
