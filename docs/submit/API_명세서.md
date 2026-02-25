# 📘 GOR API Specification

실시간 도시 데이터 기반 한강 추천 서비스 **GOR**의 Backend API 명세서입니다.  
본 문서는 실제 Django 구현 코드를 기준으로 작성되었습니다.

Base URL 예시:
```

[http://localhost:8000/](http://localhost:8000/)

````

---

## 🔐 Authentication

### POST /signup/
회원가입

**Request Body**
```json
{
  "email": "test@example.com",
  "password": "password123",
  "name": "홍길동"
}
````

**Response**

```json
{
  "message": "Signup complete!"
}
```

* 201 Created
* 이메일 중복 시 400

---

### POST /login/

로그인 (JWT 발급)

**Request Body**

```json
{
  "username": "test@example.com",
  "password": "password123"
}
```

**Response**

```json
{
  "access": "JWT_ACCESS_TOKEN",
  "refresh": "JWT_REFRESH_TOKEN",
  "name": "홍길동",
  "email": "test@example.com"
}
```

---

### POST /api/token/refresh/

JWT Access Token 재발급
(SimpleJWT 기본 API)

---

## 🌍 실시간 도시 / 공원 데이터

### GET /citydata/

실시간 전체 공원 데이터 조회

**Response**

```json
{
  "status": "success",
  "data": [
    {
      "place_name": "잠실한강공원",
      "temperature": 24,
      "population": 1200,
      "score": 87,
      "score_breakdown": {
        "congestion": 80,
        "temperature": 85,
        "population": 90
      }
    }
  ]
}
```

---

### GET /park/{name}/

단일 공원 상세 조회

* 점수 계산 포함
* 조회 로그는 별도 API에서 저장

---

### GET /nearest-park/

가까운 한강공원 추천

**Query**

```
station=잠실
```

**Response**

```json
{
  "input": "잠실",
  "matched_station": "잠실",
  "nearest": {
    "park": "잠실한강공원",
    "distance_km": 1.2
  },
  "top3": [
    { "park": "잠실한강공원", "distance_km": 1.2 },
    { "park": "뚝섬한강공원", "distance_km": 2.4 }
  ]
}
```

---

## 🌫️ 공원 대기질

### GET /parks/{name}/air-quality/

공원 실시간 대기질 조회

* 외부 API 호출
* 성공 시 히스토리 자동 저장
* 데이터 없으면 200 + 집계 중 메시지

---

### GET /parks/{name}/air-quality/history/

최근 6시간 대기질 히스토리

**Response**

```json
{
  "data": [
    {
      "time": "13:00",
      "cai": 42,
      "pm10": 28,
      "pm25": 15,
      "ozone": 0.03
    }
  ]
}
```

---

## 🔍 검색

### GET /autocomplete/

공원 이름 자동완성

**Query**

```
q=잠
```

---

### GET /search/

공원 이름 검색

**Query**

```
q=잠실
```

---

## ⭐ 추천

### GET /recommendations/today/

오늘의 공통 추천 공원

**Response**

```json
{
  "recommendations": [
    { "park": "뚝섬한강공원", "score": 92 }
  ]
}
```

---

### GET /recommendations/personal/

개인화 추천 (JWT 필요)

**Query**

```
log=true | false
```

---

### GET /recommendations/history/{park_id}/

특정 공원 추천 점수 히스토리

---

### GET /parks/{park_id}/similar/

유사 공원 추천

---

## 📊 대시보드 / 리포트

### GET /dashboard/

사용자 대시보드 요약 (JWT)

* 최근 조회
* 자주 본 공원
* 검색 키워드
* 추천 이력
* 취향 분석

---

### GET /dashboard/batch-report/

Spark 배치 분석 결과 조회 (ES)

---

### GET /report/recommend-top/

추천 많이 받은 공원 TOP 리포트

---

### GET /report/prediction-error-stats/

예측 인구 오차 통계

**Query**

```
weekday=1
base_hour=18
```

---

## 💬 채팅

### POST /chat/

단발성 채팅 응답

**Body**

```json
{
  "message": "오늘 조용한 한강 어디야?"
}
```

---

### GET /chat/stream/

SSE 기반 스트리밍 채팅

**Query**

```
q=오늘 러닝하기 좋은 한강
```

* Content-Type: `text/event-stream`

---

### POST /chatbot/click/

챗봇 추천 결과 클릭 로그

**Body**

```json
{
  "park_name": "잠실한강공원",
  "source_query": "조용한 한강"
}
```

---

## 🧾 로그 수집 (JWT)

### POST /searchlog/

검색 로그 저장

```json
{
  "query": "잠실"
}
```

---

### POST /viewlog/

공원 조회 로그 저장

```json
{
  "park": "잠실한강공원"
}
```

---

### POST /recommendlog/

추천 클릭 로그 저장

```json
{
  "park": "잠실한강공원",
  "score": 87
}
```

---

## 🩺 Health Check

### GET /health-check

서버 상태 확인용

---

## 📌 정리

* 실시간 조회 / 추천 / 로그 / 배치 리포트 API 완전 분리
* 스트리밍(SSE) + REST 혼합 구조
* 모든 무거운 계산은 서비스/배치 레이어에서 수행
* API는 **조회 + 이벤트 기록 역할만 수행**
