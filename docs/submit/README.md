# 🌉 GOR (Going against the flow of the River)

Kafka · Flink · Django · PostgreSQL · Airflow · HDFS 기반

**실시간/배치 분리형 데이터 파이프라인 + 한강 추천 웹 서비스**

---

## 📌 프로젝트 개요

GOR은 서울시 실시간 도시 데이터를 수집·정제·저장하고,
이를 기반으로 **실시간 한강 공원 현황 조회, 추천, 대시보드, 채팅 기반 추천**을 제공하는 웹 서비스입니다.

본 README는 기획 의도보다는,
**이 시스템이 실제로 어떤 기능을 수행하고,
데이터가 어떤 경로로 흐르며,
각 컴포넌트가 무엇을 책임지는지**를 설명하는 데 초점을 둡니다.

---

## 🏗️ 전체 시스템 구성

본 시스템은 다음 세 영역으로 구성됩니다.

1. **실시간 스트리밍 데이터 파이프라인**
2. **배치 분석 파이프라인**
3. **서비스(API) 및 추천 결과 서빙 레이어**

각 영역은 서로의 책임을 침범하지 않도록 분리되어 있으며,
실시간 처리 성능과 장기 분석 확장성을 동시에 만족하도록 설계되었습니다.

---

## 🔄 실시간 데이터 파이프라인

### 데이터 수집

* 데이터 출처: 서울시 실시간 도시 데이터 OpenAPI
* 수집 주기: **30분**
* 처리 단위: **단일 공원 이벤트**

### 처리 흐름

```
OpenAPI
→ python-producer
→ Kafka (citydata-raw)
→ Flink Streaming Job
→ Kafka (citydata-clean)
→ python-consumer
→ PostgreSQL
```

### 각 컴포넌트 역할

#### python-producer

* 서울시 OpenAPI 호출
* 수집된 데이터를 **가공 없이 원본 JSON 그대로** Kafka로 전송
* 서비스 레이어와 완전히 분리된 독립 수집 프로세스

#### Kafka

* 실시간 스트리밍 데이터의 중심 허브
* Producer / Consumer 간 결합도 제거
* 토픽 분리

  * `citydata-raw`: OpenAPI 원본 데이터
  * `citydata-clean`: Flink에서 정제된 데이터

#### Flink

* **실시간 데이터 정제 전용**
* 중첩 JSON 구조 파싱
* 서비스 및 추천에 필요한 필드만 추출
* 정제 결과를 Kafka로 재전송
* ❌ DB 저장, 집계, 통계, 추천 로직 수행하지 않음

#### python-consumer

* Kafka `citydata-clean` 토픽 소비
* 정제된 데이터를 PostgreSQL에 저장
* 스트리밍 계층과 저장 계층의 책임 분리

---

## 🗃️ 데이터 저장 구조

### PostgreSQL

| 테이블                  | 용도      | 저장 방식       |
| -------------------- | ------- | ----------- |
| `citydata_processed` | 실시간 조회  | UPSERT      |
| `citydata_history`   | 전체 히스토리 | INSERT-only |

* 실시간 조회 API는 **`citydata_processed`만 사용**
* 배치 분석 파이프라인은 **`citydata_history`만 사용**
* 조회 API와 사용자 행동 로그 저장 API는 명확히 분리됨

---

## 📦 배치 분석 파이프라인

### 처리 흐름

```
PostgreSQL (citydata_history)
→ Airflow DAG
→ Parquet 변환
→ HDFS
→ Spark Batch Job
→ Elasticsearch
```

### Airflow

* 배치 파이프라인 **오케스트레이션 전용**
* 수행 작업

  * PostgreSQL → HDFS 주간 백업
  * Spark 배치 Job 실행 관리
* ❌ 데이터 계산 로직 없음

### HDFS

* 장기 히스토리 데이터 저장소
* Spark 배치 분석의 원천 데이터

### Spark

* **무거운 계산 전용 배치 엔진**
* 공원별 평균 인구 집계
* 추천 로그 기반 통계 산출
* 예측 인구 대비 실제 인구 오차 분석
* 실시간 서비스 성능과 완전히 분리

---

## 🌐 서비스 레이어 (Django API)

Django는 **계산을 수행하지 않는 API 레이어**로 동작합니다.

### 주요 역할

* 실시간 공원 데이터 조회 API 제공
* 추천 결과 서빙
* 배치 분석 결과(Elasticsearch) 조회
* 사용자 행동 로그 수집

> 모든 추천 계산, 점수 산정, 통계 로직은
> **Service 계층 또는 배치 파이프라인에서 수행**되며,
> API는 결과를 조합하여 반환만 합니다.

---

## 🧠 추천 기능

### 추천 입력 데이터

* 실시간 환경 데이터 (혼잡도, 기온, 인구 등)
* 사용자 조회 / 검색 / 추천 로그

### 추천 방식

* 점수 기반 추천
* 항목별 점수 정규화
* 중복 추천 방지
* 추천 계산은 `services/` 계층에서 수행

### 추천 결과

* 공원별 추천 점수
* 항목별 기여도
* 추천 근거 설명 가능

---

## 💬 채팅 기반 추천

* 자연어 입력 기반 추천
* Elasticsearch 검색 결과 활용
* 실시간 데이터 + 사용자 맥락 반영
* SSE(Server-Sent Events) 기반 스트리밍 응답
* 채팅 API는 **계산을 직접 수행하지 않음**

---

## 🖥️ 웹 서비스 사용 방법

### Home 화면

* 실시간 공원 현황
* 오늘의 추천 TOP 3
* 배치 분석 기반 인기 공원

### Dashboard 화면

* 개인화 추천 결과
* 추천 점수 기여도 시각화
* 추천 점수 히스토리
* 배치 분석 리포트 조회

### Chat 화면

* 자연어 기반 공원 추천
* 실시간 스트리밍 응답

---

## 📁 프로젝트 디렉토리 구조

본 프로젝트는  
**실시간 스트리밍 · 배치 분석 · 서비스 레이어 · 추천 로직**을  
명확한 책임 단위로 분리하여 구성되어 있다.

단순한 폴더 나열이 아니라,  
**데이터가 흘러가는 단계별 구조를 그대로 코드 구조에 반영**한 것이 특징이다.

---

## 🔄 Streaming / Ingestion 계층

### `python-producer/`
```

python-producer/
├─ producer.py
└─ Dockerfile

```

- **역할**
  - 서울시 OpenAPI 호출 (30분 주기)
  - 실시간 도시 데이터 수집
  - 원본 JSON을 Kafka `citydata-raw` 토픽으로 전송
- **특징**
  - 데이터 가공 없음
  - 서비스/추천 로직과 완전히 분리
- **존재 이유**
  - 수집 장애가 서비스 레이어에 영향을 주지 않도록 분리

---

### `flink/`
```

flink/
├─ job.py
├─ submit.sh
└─ Dockerfile

```

- **역할**
  - Kafka `citydata-raw` 메시지 소비
  - 중첩 JSON 구조 파싱
  - 서비스에 필요한 필드만 정제
  - Kafka `citydata-clean`으로 재전송
- **의도적으로 하지 않는 것**
  - DB 저장
  - 집계 / 통계
  - 추천 로직
- **설계 포인트**
  - Stateless 스트리밍
  - 실시간 파이프라인 안정성 최우선

---

### `python-consumer/`
```

python-consumer/
├─ consumer.py
└─ Dockerfile

```

- **역할**
  - Kafka `citydata-clean` 토픽 소비
  - 정제된 데이터를 PostgreSQL에 저장
- **저장 전략**
  - `citydata_processed` : UPSERT (항상 최신 상태)
  - `citydata_history` : INSERT-only (전체 히스토리)
- **분리 이유**
  - 스트리밍 처리와 저장 책임 분리
  - DB 스키마 변경 시 스트리밍 계층 영향 최소화

---

## 🗃️ Batch / Analysis 계층

### `airflow/`
```

airflow/
└─ dags/
├─ pg_to_hdfs_backup.py
├─ recommend_top_report_dag.py
└─ prediction_error_stats_dag.py

```

- **역할**
  - 배치 파이프라인 오케스트레이션
- **DAG 구성**
  - PostgreSQL → HDFS 주간 백업
  - 추천 TOP 공원 리포트 생성
  - 예측 오차 통계 배치 분석
- **특징**
  - 계산 로직 없음
  - 실행 순서 / 스케줄 관리만 담당

---

### `spark-report/`
```

spark-report/
├─ jobs/
│  ├─ avg_population_report.py
│  ├─ recommend_top_report.py
│  └─ prediction_error_stats.py
└─ Dockerfile

```

- **역할**
  - HDFS 기반 대용량 히스토리 데이터 배치 분석
- **분석 Job**
  - 공원별 평균 인구 집계
  - 추천 로그 기반 인기 공원 산출
  - 예측 모델 성능 오차 분석
- **설계 포인트**
  - 실시간 서비스와 완전 분리
  - “Spark = 무거운 계산 전용”

---

## 🌐 Service / API 계층

### `backend-pjt/`
```

backend-pjt/
├─ hangang/
│  ├─ services/
│  │  ├─ park_score_service.py
│  │  ├─ recommend_service.py
│  │  ├─ personal_recommend_service.py
│  │  ├─ chat_service.py
│  │  ├─ dashboard_service.py
│  │  ├─ air_quality_service.py
│  │  ├─ prediction_error_service.py
│  │  └─ elasticsearch_client.py
│  ├─ views/
│  ├─ urls.py
│  └─ models.py
├─ manage.py
├─ requirements.txt
└─ Dockerfile

```

- **역할**
  - Django 기반 서비스 레이어
  - 실시간 데이터 API 제공
  - 배치 분석 결과 서빙
  - 추천 API 및 채팅 API 제공
  - 사용자 행동 로그 수집
- **services 디렉토리 특징**
  - 도메인별 서비스 로직 분리
  - 점수 계산 / 추천 / 대시보드 / 채팅 명확히 구분
- **설계 원칙**
  - 무거운 계산 없음
  - DB 조회 + 결과 조합 중심

---

## 🖥️ Frontend 계층

### `frontend/`
```

frontend/
├─ src/
│  ├─ views/
│  ├─ components/
│  ├─ stores/
│  ├─ router/
│  ├─ utils/
│  └─ data/
├─ index.html
├─ package.json
└─ Dockerfile

```

- **역할**
  - 사용자 UI 제공
- **구성**
  - Home / Dashboard / Chat 화면 분리
  - 실시간 현황 시각화
  - 추천 결과 및 점수 시각화
- **기술**
  - Vue + Vite + TailwindCSS

---

## 📚 문서 및 공통 설정

### `docs/`
- 아키텍처 설계 문서
- 파이프라인 설명
- Run Manual
- 기술 선택 배경 정리

### `docker-compose.yml`
- 전체 시스템 단일 실행 진입점
- 실시간 + 배치 + 서비스 전 구성 포함

---

## 📌 구조 요약

* **Streaming**

  * `python-producer → Kafka → Flink → python-consumer`
* **Storage**

  * PostgreSQL (실시간)
  * HDFS (장기 저장)
* **Batch**

  * Airflow + Spark
* **Service**

  * Django API + Frontend
