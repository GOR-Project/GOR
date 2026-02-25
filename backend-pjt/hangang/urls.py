from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views.auth import login, signup, check_email
from .views.citydata import get_citydata, get_single_park
from .views.park import nearest_park
from .views.logs import (
    save_search_log,
    save_recommend_log,
    save_view_log,
)
from .views.recommend import (
    recommend_today,
    similar_parks,
    autocomplete_parks,
    search_parks,
)
from .views.dashboard import (
    personal_recommendations,
    recommendation_score_history,
    dashboard,
    batch_report,
)
from .views.report import recommend_top_report, prediction_error_stats
from .views.chat import chat, chat_stream
from .views.views_chatbot import chatbot_click
from .views.park import nearest_park, park_air_quality, air_quality_history

urlpatterns = [
    # 로그인 / 회원가입
    path("login/", login, name="login"),
    path("signup/", signup, name="signup"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/check-email/", check_email),

    # 실시간 데이터
    path("citydata/", get_citydata, name="get_citydata"),

    # 단일 공원 조회
    path("park/<str:name>/", get_single_park, name="get_single_park"),

    # 검색
    path("autocomplete/", autocomplete_parks),
    path("search/", search_parks, name="search_parks"),

    # 가까운 공원 추천
    path("nearest-park/", nearest_park),

    # 공원별 대기질 정보
    path("parks/<str:name>/air-quality/", park_air_quality),
    path("parks/<str:park_name>/air-quality/history/", air_quality_history),

    # 추천 API
    path("recommendations/today/", recommend_today),
    path("recommendations/personal/", personal_recommendations),
    path("recommendations/history/<int:park_id>/", recommendation_score_history),
    path("parks/<int:park_id>/similar/", similar_parks),

    # 채팅
    path("chat/", chat),
    path("chat/stream/", chat_stream),
    path("chatbot/click/", chatbot_click),

    # 리포트
    path("report/recommend-top/", recommend_top_report),
    path("dashboard/batch-report/", batch_report),

    # 대시보드
    path("dashboard/", dashboard),
    path("report/prediction-error-stats/", prediction_error_stats),

    # 로그 저장 API
    path("searchlog/", save_search_log),
    path("recommendlog/", save_recommend_log),
    path("viewlog/", save_view_log),
]
