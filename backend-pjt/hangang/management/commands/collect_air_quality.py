# hangang/management/commands/collect_air_quality.py

from django.core.management.base import BaseCommand
from hangang.data.park_district_map import PARK_DISTRICT_MAP
from hangang.services.air_quality_service import fetch_air_quality, save_air_quality


class Command(BaseCommand):
    help = "Collect air quality for all parks and save to AirQualityHistory."

    def handle(self, *args, **options):
        ok = 0
        fail = 0

        for park_name, district_code in PARK_DISTRICT_MAP.items():
            try:
                data = fetch_air_quality(district_code)
                if data:
                    save_air_quality(park_name, data)
                    ok += 1
                else:
                    fail += 1
            except Exception as e:
                fail += 1
                self.stderr.write(f"[FAIL] {park_name}: {e}")

        self.stdout.write(self.style.SUCCESS(f"Done. ok={ok}, fail={fail}"))
