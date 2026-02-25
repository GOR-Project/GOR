# backend-pjt/hangang/services/personalization.py

import numpy as np
from hangang.models import (
    Park,
    SearchLog,
    UserRecommendLog,
    ParkViewLog,
)

VECTOR_DIM = 1536


def normalize(v: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(v)
    return v if norm == 0 else v / norm


def compute_user_preference(user):
    """
    사용자 행동 로그 기반 취향 벡터 생성
    return: np.ndarray | None
    """

    if not user or not user.is_authenticated:
        return None

    vectors = []
    weights = []

    # --------------------------------------------------
    # 1️⃣ 실제 클릭한 공원 (가장 강한 신호)
    # --------------------------------------------------
    view_logs = (
        ParkViewLog.objects
        .filter(user=user)
        .select_related("park")
        .order_by("-created_at")[:20]
    )

    for log in view_logs:
        if log.park.embedding:
            vectors.append(np.array(log.park.embedding))
            weights.append(1.0)

    # --------------------------------------------------
    # 2️⃣ 추천 로그 (점수 기반 가중치)
    # --------------------------------------------------
    recommend_logs = (
        UserRecommendLog.objects
        .filter(user=user)
        .select_related("park")
        .order_by("-created_at")[:20]
    )

    for log in recommend_logs:
        if log.park.embedding:
            vectors.append(np.array(log.park.embedding))
            weights.append(0.6 + log.score / 200)  # 점수 반영

    # --------------------------------------------------
    # 3️⃣ 검색 로그 (공원 이름 매칭)
    # --------------------------------------------------
    search_logs = (
        SearchLog.objects
        .filter(user=user)
        .order_by("-created_at")[:20]
    )

    for log in search_logs:
        park = Park.objects.filter(name__icontains=log.query).first()
        if park and park.embedding:
            vectors.append(np.array(park.embedding))
            weights.append(0.3)

    if not vectors:
        return None

    weighted = np.average(vectors, axis=0, weights=weights)
    return normalize(weighted)
