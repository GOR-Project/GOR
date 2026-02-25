# hangang/services/park_score_service.py

from datetime import datetime


# -------------------------------------------------
# 혼잡도 → 점수 (낮을수록 좋음)
# -------------------------------------------------
def congestion_to_score(level: str) -> int:
    return {
        "여유": 100,
        "보통": 70,
        "약간 붐빔": 40,
        "붐빔": 10,
    }.get(level, 50)


# -------------------------------------------------
# 계절별 쾌적 온도
# -------------------------------------------------
def get_comfort_temp(month: int) -> int:
    if 6 <= month <= 8:      # 여름
        return 26
    if 3 <= month <= 5:      # 봄
        return 20
    if 9 <= month <= 11:     # 가을
        return 18
    return 10                # 겨울


def temperature_score(temp: float) -> int:
    month = datetime.now().month
    comfort = get_comfort_temp(month)
    diff = abs(temp - comfort)
    return max(0, 100 - diff * 10)


# -------------------------------------------------
# 인구 점수 (평균 기준)
# -------------------------------------------------
def population_score(min_p: int, max_p: int) -> int:
    avg = (min_p + max_p) / 2
    return max(0, 100 - min(avg / 50, 100))


# -------------------------------------------------
# 최종 공원 점수 (단일 기준)
# -------------------------------------------------
def calculate_park_score(data: dict) -> int:
    congestion = congestion_to_score(
        data.get("live_congestion_level")
    )

    temperature = temperature_score(
        float(data.get("temperature", 0))
    )

    population = population_score(
        int(data.get("live_population_min", 0)),
        int(data.get("live_population_max", 0)),
    )

    score = round(
        congestion * 0.4 +
        temperature * 0.35 +
        population * 0.25
    )

    return {
        "score": score,
        "breakdown": {
            "congestion": congestion,
            "temperature": temperature,
            "population": population,
        }
    }
