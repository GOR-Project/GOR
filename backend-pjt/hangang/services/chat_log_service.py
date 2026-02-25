# backend-pjt/hangang/services/chat_log_service.py

from typing import List, Optional, Dict
from django.db import transaction

from hangang.models import (
    Park,
    SearchLog,
    UserRecommendLog,
    ParkViewLog,
)


def log_chat_query(user, query: str) -> None:
    """
    챗봇 질문 = 검색 의도
    → SearchLog 로 통합
    """
    if not query:
        return

    SearchLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        query=query,
    )


@transaction.atomic
def log_chat_recommendations(user, query: str, parks: List[Dict]) -> None:
    """
    챗봇이 추천한 공원들
    → UserRecommendLog 로 통합
    """

    if not getattr(user, "is_authenticated", False):
        return

    for idx, p in enumerate(parks[:3]):
        park_name = p.get("name")
        if not park_name:
            continue

        park = Park.objects.filter(name=park_name).first()
        if not park:
            continue

        UserRecommendLog.objects.create(
            user=user,
            park=park,
            score=int(p.get("final_score", 0) or 0),
            reason_json={
                "query": query,
                "rank": idx + 1,
                "scores": p.get("scores", {}),
                "reason": p.get("reason", ""),
            },
        )


def log_chatbot_click(
    user,
    park_name: str,
    source_query: Optional[str] = None,
) -> None:
    """
    챗봇 카드 클릭 = 실제 행동
    → ParkViewLog 로 통합
    """

    if not getattr(user, "is_authenticated", False):
        return

    park = Park.objects.filter(name=park_name).first()
    if not park:
        return

    ParkViewLog.objects.create(
        user=user,
        park=park,
    )
