from django.conf import settings
from django.db import models
from pgvector.django import VectorField


class Park(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    embedding = VectorField(dimensions=1536, null=True)  # 추천용 임베딩
    image_url = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name


# ============================
# 🔵 사용자 검색 로그
# ============================
class SearchLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    query = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "created_at"]),
        ]


# ============================
# 🔵 챗봇 추천 로그 (개인화 핵심)
# ============================
class UserRecommendLog(models.Model):
    """
    - 챗봇이 추천한 공원 로그
    - rank / score 기반 개인화에 사용
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    park = models.ForeignKey(
        Park,
        on_delete=models.CASCADE
    )
    score = models.IntegerField(default=0)
    reason_json = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["park", "created_at"]),
        ]


# ============================
# 🔵 공원 상세 조회 로그 (강한 선호 신호)
# ============================
class ParkViewLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    park = models.ForeignKey(
        Park,
        on_delete=models.CASCADE
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["park", "created_at"]),
        ]


# ============================
# 🔵 대기질 이력
# ============================
class AirQualityHistory(models.Model):
    park_name = models.CharField(max_length=100)
    measured_at = models.DateTimeField()

    cai = models.IntegerField(null=True)
    cai_grade = models.CharField(max_length=20, null=True)
    pm10 = models.FloatField(null=True)
    pm25 = models.FloatField(null=True)
    ozone = models.FloatField(null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["park_name", "measured_at"]),
        ]
        unique_together = ("park_name", "measured_at")
