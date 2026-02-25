# python-producer/producer.py

# ---------------------------------------------------------
# RAW Producer (독립 실행)
# - 30분마다 서울시 OPEN API 호출
# - 각 한강 공원 데이터를 Kafka 'citydata-raw' 토픽으로 전송
# - Docker container로 실행됨
# ---------------------------------------------------------


import time
import os
import json
import requests
from kafka import KafkaProducer
from urllib.parse import quote

# 환경 변수에서 API Key 불러오기
api_key = os.getenv("API_KEY")

KAFKA_BOOTSTRAP = "kafka:29092"
KAFKA_TOPIC = "citydata-raw"

# 한강 공원 리스트
PARK_LIST = [
    "강서한강공원", "광나루한강공원", "난지한강공원", "뚝섬한강공원", "망원한강공원",
    "반포한강공원", "양화한강공원", "여의도한강공원", "이촌한강공원",
    "잠실한강공원", "잠원한강공원", "노들섬"
]

# -------------------------------
# Kafka Producer 안정적으로 생성
# -------------------------------
def connect_kafka():
    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=[KAFKA_BOOTSTRAP],
                value_serializer=lambda v: json.dumps(v).encode("utf-8")
            )
            print("✔ Kafka Producer connected")
            return producer
        except Exception as e:
            print("⏳ Waiting for Kafka...", e)
            time.sleep(2)

producer = connect_kafka()


# -------------------------------
# 서울시 API 호출
# -------------------------------
def fetch_and_publish():
    for place in PARK_LIST:
        encoded = quote(place)
        url = f"http://openapi.seoul.go.kr:8088/{api_key}/json/citydata/1/5/{encoded}"

        try:
            res = requests.get(url)
            if res.status_code == 200:
                data = res.json()

                payload = {
                    "place": place,
                    "raw": data
                }

                producer.send(KAFKA_TOPIC, payload)
                producer.flush()

                print(f"📤 Sent RAW → Kafka: {place}")
            else:
                print(f"❌ API Error ({place}): HTTP {res.status_code}")

        except Exception as e:
            print(f"❌ Request Exception ({place}):", e)


# -------------------------------
# 메인 루프 (30분 자동 수집)
# -------------------------------
def main():
    print("🚀 RAW Producer Started (30분 주기 자동 수집)\n")

    while True:
        print("📡 Fetching Seoul City Data...")
        fetch_and_publish()

        print("⏳ Waiting 30 minutes...\n")
        time.sleep(1800)  # 30분


if __name__ == "__main__":
    main()
