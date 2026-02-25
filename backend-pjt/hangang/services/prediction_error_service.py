# backend-pjt/hangang/services/prediction_error_service.py

from django.db import connection
from django.utils import timezone


def get_prediction_error_stats(weekday=None, base_hour=None):
    """
    (weekday, base_hour) 기준 horizon=1/2 평균 오차 조회
    - weekday: Spark 기준 (1=일요일 ... 7=토요일)
    - base_hour: 0~23
    """

    if weekday is None or base_hour is None:
        now = timezone.localtime()

        # Python weekday: 월=0..일=6
        py_weekday = now.weekday()
        # Spark dayofweek: 일=1..토=7
        spark_weekday = ((py_weekday + 1) % 7) + 1

        weekday = spark_weekday
        base_hour = now.hour
    else:
        weekday = safe_int(weekday)
        base_hour = safe_int(base_hour)

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT horizon, avg_error_rate, sample_count
            FROM prediction_error_stats_hourly
            WHERE weekday = %s AND base_hour = %s
            """,
            [weekday, base_hour],
        )
        rows = cursor.fetchall()

    result = {
        "weekday": int(weekday),
        "base_hour": int(base_hour),
        "horizon_1h": None,
        "horizon_2h": None,
        "sample_count_1h": 0,
        "sample_count_2h": 0,
    }

    for h, avg_err, cnt in rows:
        if int(h) == 1:
            result["horizon_1h"] = float(avg_err)
            result["sample_count_1h"] = int(cnt)
        elif int(h) == 2:
            result["horizon_2h"] = float(avg_err)
            result["sample_count_2h"] = int(cnt)

    return result


def safe_int(v):
    try:
        return int(v)
    except Exception:
        return 0
