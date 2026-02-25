# Kafka + Flink + Django + PostgreSQL + Airflow + HDFS 실시간/배치 데이터 파이프라인 아키텍처

이 문서는 **공공데이터 수집 → Kafka → Flink Streaming → PostgreSQL(실시간 저장) → Django API → Frontend**로 이어지는 실시간 파이프라인과, **PostgreSQL → HDFS 장기 백업(Airflow)**로 이어지는 배치 파이프라인, 이를 활용한 개인화 추천 · 대시보드 · 대화형 추천 서비스의 전체 구조를 설명합니다.

---

사용 데이터:
1. 서울시 실시간 도시 데이터 (https://data.seoul.go.kr/dataList/OA-21285/A/1/datasetView.do)
2. 서울시 실시간 자치구별 대기환경 데이터 (https://data.seoul.go.kr/dataList/OA-1200/S/1/datasetView.do)

모든 데이터는 30분 주기로 수집되며,
단일 공원 단위의 이벤트 스트림으로 처리된다.

---

# 0. 프로젝트 배경 및 문제 정의

**서울시 공공 데이터**는 다음과 같은 특성을 가진다.

* 실시간 업데이트 빈도가 높음
* JSON 구조가 복잡하고 중첩 깊음
* 조회 대상(공원, 지역)이 다수
* 장기적으로 분석 가치가 큼

기존의 **단일 DB 기반 구조**에서는 다음 문제가 발생한다.

* 실시간 조회 트래픽과 장기 분석 쿼리가 충돌
* 데이터 누적으로 인한 DB 성능 저하
* 무거운 집계 로직이 API 응답 속도에 직접 영향
* 사용자 행동 로그를 활용한 추천 구조 부재

**해결 전략 (핵심 설계 철학)**

본 프로젝트는 다음 원칙을 따른다.

1. 실시간 처리와 배치 분석의 완전한 분리
2. 스트리밍 계층은 정제까지만 담당
3. 저장은 목적에 따라 계층화
4. 무거운 계산은 배치로 이동
5. 서비스 레이어는 조회와 조합에 집중

---

---

# 1. 전체 아키텍처 개요

본 시스템은 다음 세 영역으로 구성된다.

1. 실시간 스트리밍 데이터 파이프라인
2. 배치 분석 파이프라인
3. 추천·대시보드·채팅을 포함한 서비스 레이어

```
[서울시 OpenAPI]
        ↓
[python-producer]  (30분 주기 수집)
        ↓
Kafka ─── citydata-raw
        ↓
[Flink Streaming Job]
        ↓
Kafka ─ citydata-clean
(JSON 구조 해석 + 필드 정제)
        ↓
[python-consumer]
   ├─ PostgreSQL(citydata_processed: 최신 상태, UPSERT)
   └─ PostgreSQL(citydata_history: 전체 히스토리, INSERT-only)
        ↓
[Django API]
        ↓
[Frontend]

---

(배치 파이프라인)
PostgreSQL(citydata_history)
        ↓ (주 1회, Airflow DAG)
[Parquet 변환]
        ↓
[HDFS (/citydata/history)]
        ↓
[Spark Batch Job]
   ├─ 공원별 평균 인구
   ├─ 추천 로그 기반 통계
   └─ 예측 오차 분석
        ↓
[Elasticsearch]
        ↓
[Django API]
        ↓
[Frontend Dashboard (배치 리포트)]
```
![architecture](architecture_diagram.png)

---

# 2. 각 컴포넌트 역할

| 컴포넌트                                     | 역할                                         |
| ---------------------------------------- | ------------------------------------------ |
| **python-producer**                      | 서울시 OpenAPI 호출 (30분 주기) → raw JSON → Kafka |
| **Kafka**                                | 실시간 스트리밍 메시지 브로커                           |
| **Flink Streaming Job**                  | raw 데이터 정제(clean) 후 Kafka로 재전송             |
| **python-consumer**                      | 정제 데이터 → PostgreSQL 저장                     |
| **PostgreSQL**                           | 실시간 데이터 저장 + 배치 분석 원천 데이터                  |
| **Django**                               | REST API 제공 (실시간 + 배치 데이터)                 |
| **Frontend(Vue)**                        | 실시간 현황 + 배치 분석 결과 시각화                      |
| **Airflow**                              | 주간 배치 워크플로우 스케줄링                           |
| **HDFS**                                 | 장기 데이터 저장소                                 |
| **Spark**                                | 대용량 배치 분석 (공원별 평균 인구 등)                    |
| **Elasticsearch**                        | 배치 분석 결과 서빙 및 빠른 조회                        |
| **Kafka UI / Flink Dashboard / Adminer** | 파이프라인 모니터링                                 |
| **Recommendation Engine**                | 실시간 환경 + 사용자 로그 기반 추천 점수 계산 |
| **Chat Recommendation**                  | LLM 기반 대화형 추천 (SSE 스트리밍) |
| **User Log Collector**                   | 검색/조회/추천 로그 수집 및 피드백 루프 구성 |


---

# 3. PostgreSQL 테이블

## (1) 최신 상태 테이블: `citydata_processed`

* 공원별 항상 1행
* place_name 기준 UPSERT
* 실시간 API 조회 최적화

→ “지금 상태를 빠르게 보여주기 위한 테이블”

## (2) 전체 히스토리 테이블: `citydata_history`

* 모든 스냅샷 누적
* created_at 포함
* 배치 분석 전용

→ “시간 축 분석을 위한 원천 데이터”

---

# 4. Flink Streaming Job (job.py)

Flink는 다음 역할만 수행한다.

1. Kafka(citydata-raw) 메시지 수신
2. 복잡한 중첩 JSON 구조 해석
3. 서비스에 필요한 필드만 정제
4. Kafka(citydata-clean)으로 재전송

※ DB 저장 / 집계 / 추천 로직은 포함하지 않음

→ 스트리밍 계층의 단순성과 안정성 확보

---

# 5. python-consumer → PostgreSQL 저장

python-consumer는 정제된 데이터를 받아 **두 테이블로 저장**합니다.

* **citydata_processed** → UPSERT (항상 최신 상태 유지)
* **citydata_history** → INSERT only (전체 히스토리 보관)

이로써 **조회 성능**과 **분석 확장성**을 동시에 확보한다.

---

# 6. PostgreSQL → HDFS (Airflow) 주간 백업

Airflow가 매주 자동 실행하여 PostgreSQL 데이터를 HDFS로 저장합니다.

백업 흐름:

```
1) Airflow DAG 실행 (매주 월요일 00:00)
2) PostgreSQL citydata_history 조회
3) Parquet로 포맷 변환 (Spark 친화적)
4) HDFS /citydata/history/ 경로로 업로드
5) PostgreSQL history 테이블 정리
```

이로써:

* PostgreSQL은 실시간 데이터 위주 관리(용량 증가 방지)
* HDFS는 장기 분석/빅데이터 처리용 저장소 역할 수행

---

# 7. Home / Dashboard 화면 역할 분리
🏠 Home 화면

* 오늘의 추천 TOP3 (공통)
* 추천 많이 받은 공원 TOP3 (Spark 배치 리포트)
* 실시간 환경 + 배치 통계 중심

📊 Dashboard 화면

* 나를 위한 개인화 추천
* 추천 점수 도넛 차트 (기여도 %)
* 점수 변화 히스토리 (Line Chart)
* 추천/조회 로그 기반 분석 

→ **실시간 정보와 개인화 분석의 명확한 분리**

---

# 8. Spark Batch 분석 (공원별 평균 인구)

Spark는 HDFS에 저장된 히스토리 데이터를 기반으로 배치 분석을 수행합니다.

**분석 내용**
* 공원별 평균 인구 집계
* 추천 로그 기반 TOP 공원 산출
* 예측 인구 vs 실제 인구 오차 통계

모든 결과는 Elasticsearch 또는 PostgreSQL에 적재되어
API에서는 단순 조회만 수행한다.

---

# 9. 채팅 기반 추천 기능 (Chat Recommendation)

본 시스템은 LLM 기반 채팅 인터페이스를 통해
사용자가 자연어로 공원을 추천받을 수 있도록 설계되었다.

- Elasticsearch 기반 검색
- 실시간 도시 데이터 조회
- 사용자 선호 임베딩 활용
- SSE(Server-Sent Events) 기반 스트리밍 응답

이를 통해 기존 카드형 추천을 보완하는
**대화형 추천 UX**를 제공한다.

---

# 10. Elasticsearch → Django API → Frontend

Spark 배치 결과는 Elasticsearch에 적재되어 서빙 레이어로 사용됩니다.

Frontend에서는:

* **전체 공원 평균 인구 (배치 분석)**
* **실시간 데이터와 분리된 통계 지표**
로 활용됩니다.

---

# 11. 구축 후 기대 효과

- 실시간·배치 파이프라인의 책임 분리
- 스트리밍 안정성 확보
- PostgreSQL 부하 최소화
- Spark + ES 기반 고성능 분석 서빙
- 사용자 행동 로그 기반 추천 고도화
- 추천 · 대시보드 · 채팅을 포함한 데이터 서비스 완성

---

# 요약

“실시간 도시 데이터를 스트리밍으로 정제하고,
장기 분석은 배치로 분리하여
개인화 추천과 대시보드를 안정적으로 제공하는
확장 가능한 데이터 엔지니어링 아키텍처”
