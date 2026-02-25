# Documentation Overview

이 디렉토리는  
**Kafka + Flink + Django + PostgreSQL + Airflow + HDFS 기반 실시간·배치 분리형 데이터 파이프라인**  
프로젝트의 아키텍처와 주요 기술 스택에 대한 **설계 의도와 책임 범위**를 정리한 문서 모음이다.

각 문서는 “무엇을 구현했는가”보다  
**“왜 이런 구조와 기술을 선택했는가”**를 설명하는 데 초점을 둔다.

---

## 📌 전체 아키텍처

### `Architecture.md`
- 프로젝트 전체 아키텍처 개요
- 실시간 스트리밍 파이프라인과 배치 분석 파이프라인의 분리 구조
- 데이터 흐름 및 서비스 레이어 구성 설명

### `architecture_diagram.md` / `architecture_diagram.png`
- 전체 아키텍처 시각화
- 실시간 파이프라인 / 배치·추천 파이프라인 다이어그램

---

## 📂 streaming/

> **실시간 데이터 수집 및 스트리밍 처리 계층**

### `kafka.md`
- Kafka를 실시간 스트리밍 허브로 사용한 이유
- raw / clean 토픽 분리 설계
- Producer–Consumer 결합 제거 전략

### `flink.md`
- Flink를 실시간 정제 전용 엔진으로 사용한 이유
- “정제만 하고 저장하지 않는” 설계 철학
- Spark와의 역할 분리 기준

---

## 📂 batch/

> **배치 분석 및 대용량 처리 계층**

### `spark.md`
- Spark를 실시간 처리에 사용하지 않은 이유
- 대용량 히스토리 집계, 추천 통계, 예측 성능 평가 역할
- “Spark = 무거운 계산 전용” 설계 원칙

### `airflow.md`
- 배치 파이프라인 오케스트레이션 구조
- PostgreSQL → HDFS → Spark 흐름 관리
- DAG 기반 스케줄링 설계 의도

---

## 📂 storage/

> **데이터 저장 및 계층화 전략**

### `postgresql.md`
- 실시간 조회와 분석을 분리한 테이블 설계
- citydata_processed / citydata_history 분리 이유
- UPSERT vs INSERT-only 전략

### `hdfs.md`
- 장기 히스토리 데이터 저장소로서의 역할
- Spark 배치 분석과의 연계 구조
- PostgreSQL 부하 최소화를 위한 저장 전략

---

## 📂 service/

> **서비스 레이어 및 추천 시스템**

### `django.md`
- API 중심 서비스 레이어로서 Django의 역할
- 실시간 데이터, 배치 결과, 추천 API 제공 구조
- “계산하지 않는 API” 설계 철학

### `recommendation.md`
- 실시간 환경 데이터 + 사용자 행동 로그 기반 추천 구조
- 점수 기반 하이브리드 추천 설계
- ML 모델 대신 해석 가능한 추천을 선택한 이유

---

## 📄 기타 문서

### `project_plan.md`
- 프로젝트 기획 배경
- 목표 및 단계별 구현 계획

### `Run_Manual.md`
- Docker 기반 전체 시스템 실행 방법
- 개발 및 테스트 환경 구성 가이드

---

## 🎯 문서 활용 가이드

- **아키텍처 이해** → `Architecture.md` + 다이어그램
- **실시간 파이프라인 설명** → `streaming/`
- **배치 분석 구조 설명** → `batch/`
- **저장 전략 설명** → `storage/`
- **추천·서비스 설명** → `service/`

이 문서 구조는  
단순한 구현 설명을 넘어,  
**아키텍처 설계 의사결정을 기록한 기술 문서**를 목표로 한다.
