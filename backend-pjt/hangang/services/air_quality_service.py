# backend-pjt/hangang/services/air_quality_service.py

import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from django.utils import timezone

from ..models import AirQualityHistory

AIR_KEY = os.getenv("AIR_KEY")

BASE_URL = (
    "http://openapi.seoul.go.kr:8088/"
    "{key}/xml/ListAirQualityByDistrictService/1/5/{district_code}"
)

def fetch_air_quality(district_code: str) -> dict | None:
    if not AIR_KEY:
        raise RuntimeError("AIR_KEY is not set")

    url = BASE_URL.format(key=AIR_KEY, district_code=district_code)

    res = requests.get(url, timeout=5)
    res.raise_for_status()

    root = ET.fromstring(res.text)
    row = root.find("row")
    if row is None:
        return None

    def get(tag):
        el = row.find(tag)
        return el.text.strip() if el is not None and el.text else None

    return {
        "measured_at": get("MSRMT_YMD"),
        "district": get("MSRSTN_NM"),
        "cai": int(get("CAI")) if get("CAI") else None,
        "cai_grade": get("CAI_GRD"),
        "pm10": float(get("PM")) if get("PM") else None,
        "pm25": float(get("FPM")) if get("FPM") else None,
        "ozone": float(get("OZON")) if get("OZON") else None,
    }

def save_air_quality(park_name: str, data: dict):
    measured_at = datetime.strptime(data["measured_at"], "%Y%m%d%H%M")

    if timezone.is_naive(measured_at):
        measured_at = timezone.make_aware(
            measured_at,
            timezone.get_current_timezone(),
        )

    AirQualityHistory.objects.update_or_create(
        park_name=park_name,
        measured_at=measured_at,
        defaults={
            "cai": data["cai"],
            "cai_grade": data["cai_grade"],
            "pm10": data["pm10"],
            "pm25": data["pm25"],
            "ozone": data["ozone"],
        },
    )
