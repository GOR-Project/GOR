# flink/job.py

# ---------------------------------------------------------
# PyFlink Streaming Job
# - Kafka 'citydata-raw' → 정제(clean_citydata) → 'citydata-clean'
# - Flink JobManager가 기동되면 submit.sh에서 자동 실행됨
# ---------------------------------------------------------


from pyflink.common.serialization import SimpleStringSchema
from pyflink.common.typeinfo import Types
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.datastream.connectors import FlinkKafkaConsumer, FlinkKafkaProducer
import json


def clean_citydata(raw_json: str) -> str:
    """
    citydata-raw 토픽에 들어온 JSON에서
    아래 22개 필드만 뽑아서 citydata-clean 토픽으로 보내는 함수.

    1) place_name                 ← CITYDATA.AREA_NM
    2) live_congestion_level      ← LIVE_PPLTN_STTS[0].AREA_CONGEST_LVL

    4) live_population_min        ← LIVE_PPLTN_STTS[0].AREA_PPLTN_MIN
    5) live_population_max        ← LIVE_PPLTN_STTS[0].AREA_PPLTN_MAX
    6) live_population_time       ← LIVE_PPLTN_STTS[0].PPLTN_TIME
    7) fcst1_time                 ← FCST_PPLTN[0].FCST_TIME
    8) fcst1_congestion_level     ← FCST_PPLTN[0].FCST_CONGEST_LVL
    9) fcst1_population_min       ← FCST_PPLTN[0].FCST_PPLTN_MIN
    10) fcst1_population_max      ← FCST_PPLTN[0].FCST_PPLTN_MAX
    11) fcst2_time                ← FCST_PPLTN[1].FCST_TIME
    12) fcst2_congestion_level    ← FCST_PPLTN[1].FCST_CONGEST_LVL
    13) fcst2_population_min      ← FCST_PPLTN[1].FCST_PPLTN_MIN
    14) fcst2_population_max      ← FCST_PPLTN[1].FCST_PPLTN_MAX
    15) road_traffic_index        ← ROAD_TRAFFIC_STTS.AVG_ROAD_DATA.ROAD_TRAFFIC_IDX
    16) road_traffic_time         ← ROAD_TRAFFIC_STTS.AVG_ROAD_DATA.ROAD_TRAFFIC_TIME
    17) temperature               ← WEATHER_STTS[0].TEMP
    18) sensible_temp             ← WEATHER_STTS[0].SENSIBLE_TEMP
    19) precipitation             ← WEATHER_STTS[0].PRECIPITATION
    20) sunrise                   ← WEATHER_STTS[0].SUNRISE
    21) sunset                    ← WEATHER_STTS[0].SUNSET
    22) weather_time              ← WEATHER_STTS[0].WEATHER_TIME
    """

    try:
        data = json.loads(raw_json)

        # views.py에서 {"place": ..., "raw": { ... }} 구조로 보냄
        root = data.get("raw", {})
        c = root.get("CITYDATA", {})

        # 인구 정보
        ppl_list = c.get("LIVE_PPLTN_STTS", []) or []
        ppl = ppl_list[0] if ppl_list else {}

        # 예측 인구 정보 (최대 2개만 사용)
        fcst_list = ppl.get("FCST_PPLTN", []) or []
        fc1 = fcst_list[0] if len(fcst_list) >= 1 else {}
        fc2 = fcst_list[1] if len(fcst_list) >= 2 else {}

        # 날씨 정보
        weather_list = c.get("WEATHER_STTS", []) or []
        weather = weather_list[0] if weather_list else {}

        # 도로 소통 정보
        road = (c.get("ROAD_TRAFFIC_STTS") or {}).get("AVG_ROAD_DATA") or {}

        cleaned = {
            "place_name": c.get("AREA_NM"),
            "live_congestion_level": ppl.get("AREA_CONGEST_LVL"),
            
            "live_population_min": ppl.get("AREA_PPLTN_MIN"),
            "live_population_max": ppl.get("AREA_PPLTN_MAX"),
            "live_population_time": ppl.get("PPLTN_TIME"),

            "fcst1_time": fc1.get("FCST_TIME"),
            "fcst1_congestion_level": fc1.get("FCST_CONGEST_LVL"),
            "fcst1_population_min": fc1.get("FCST_PPLTN_MIN"),
            "fcst1_population_max": fc1.get("FCST_PPLTN_MAX"),

            "fcst2_time": fc2.get("FCST_TIME"),
            "fcst2_congestion_level": fc2.get("FCST_CONGEST_LVL"),
            "fcst2_population_min": fc2.get("FCST_PPLTN_MIN"),
            "fcst2_population_max": fc2.get("FCST_PPLTN_MAX"),

            "road_traffic_index": road.get("ROAD_TRAFFIC_IDX"),
            "road_traffic_time": road.get("ROAD_TRAFFIC_TIME"),

            "temperature": weather.get("TEMP"),
            "sensible_temp": weather.get("SENSIBLE_TEMP"),
            "precipitation": weather.get("PRECIPITATION"),
            "sunrise": weather.get("SUNRISE"),
            "sunset": weather.get("SUNSET"),
            "weather_time": weather.get("WEATHER_TIME"),
        }

        return json.dumps(cleaned, ensure_ascii=False)

    except Exception as e:
        # 혹시 모를 디버깅용
        return json.dumps({"error": str(e), "raw": raw_json}, ensure_ascii=False)


def main():
    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(1)

    # citydata-raw에서 읽기
    source = FlinkKafkaConsumer(
        topics="citydata-raw",
        deserialization_schema=SimpleStringSchema(),
        properties={
            "bootstrap.servers": "kafka:29092",
            "group.id": "flink-cleaner-v2",
            "auto.offset.reset": "earliest",
        },
    )

    raw_stream = env.add_source(source)

    # 필요하면 주석 해제해서 원본 디버깅
    # raw_stream.print()

    cleaned_stream = raw_stream.map(clean_citydata, output_type=Types.STRING())

    # citydata-clean으로 쓰기
    cleaned_stream.add_sink(
        FlinkKafkaProducer(
            topic="citydata-clean",
            serialization_schema=SimpleStringSchema(),
            producer_config={"bootstrap.servers": "kafka:29092"},
        )
    )

    env.execute("CityData Cleaning Pipeline")


if __name__ == "__main__":
    main()
