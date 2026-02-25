# 📌 Run_Manual.md

이 문서는 전체 프로젝트(Frontend + Backend + Kafka + Flink + PostgreSQL + Elasticsearch + Airflow + HDFS)를 **Docker만으로 한 번에 실행**하는 방법을 설명합니다.
로컬 PC에 Node.js, Python, PostgreSQL 등을 따로 설치할 필요 없습니다.
Docker만 설치되어 있으면 전체 개발 환경이 자동으로 구성됩니다.

---

# 🚀 1. 사전 준비

## ✔ 1) Docker & Docker Compose 설치

[https://www.docker.com/products/docker-desktop/](https://www.docker.com/products/docker-desktop/)

설치 후 정상 작동 확인:

```bash
docker -v
docker compose version
```

---

## ✔ 2) 환경 변수 (.env) 설정

### 1) 프로젝트 루트 이동

```bash
cd C:\Users\SSAFY\Desktop\de-project
```

### 2) `.env` 파일 생성

프로젝트 루트에 `.env` 파일을 만들고 아래 내용을 입력합니다.

```
API_KEY=여기에_서울시_API_KEY
GMS_KEY=여기에_OPENAI_KEY
AIR_key=여기에_서울시_환경정보_API_KEY
```

> 🔎 **주의**: Django settings 및 python-producer / Airflow 등이 이 키를 사용합니다.

---

# 🚀 2. 실행 방법

## ✔ 1) 프로젝트 루트 이동

```bash
cd C:\Users\SSAFY\Desktop\de-project
```

## ✔ 2) 전체 Docker Compose 실행

```bash
docker compose up -d --build
```

📌 이 명령 하나면 아래 모든 서비스가 자동 실행됩니다:

* Django Backend (PostgreSQL 연결 + 자동 migrate)
* Vue Frontend (Node 20 기반)
* PostgreSQL (citydata DB + 볼륨으로 영구 저장)
* Adminer (PostgreSQL GUI)
* Kafka + Zookeeper
* Kafka UI (주요 토픽 모니터링)
* Flink JobManager / TaskManager
* python-producer (서울시 OpenAPI → Kafka raw)
* python-consumer (Kafka clean → PostgreSQL)
* Elasticsearch
* **Airflow Webserver + Scheduler**
* **HDFS (NameNode + DataNode)**

즉, **실시간 파이프라인 + 장기 데이터 저장 배치 파이프라인까지 전체가 한 번에 올라갑니다.**

---

## ✔ 필요 시 재빌드

> ⚠ `-v` 옵션 사용 시 PostgreSQL/HDFS 등의 모든 볼륨이 삭제되어 **데이터가 초기화됩니다.**

```bash
docker compose down -v
docker compose build --no-cache
docker compose up -d
```

---

# 🚀 3. 서비스 접속 주소

| 서비스                        | URL                                                                      |
| -------------------------- | ------------------------------------------------------------------------ |
| **Frontend (Vue)**         | [http://localhost:5173](http://localhost:5173)                           |
| **Backend (Django API)**   | [http://localhost:8000/api/citydata](http://localhost:8000/api/citydata) |
| **Adminer (Postgres GUI)** | [http://localhost:8082](http://localhost:8082)                           |
| **Kafka UI**               | [http://localhost:8085](http://localhost:8085)                           |
| **Flink Dashboard**        | [http://localhost:8083](http://localhost:8083)                           |
| **Elasticsearch**          | [http://localhost:9200](http://localhost:9200)                           |
| **Airflow Web UI**         | [http://localhost:8080](http://localhost:8080)                           |
| **HDFS NameNode UI**       | [http://localhost:9870](http://localhost:9870)                           |

---

# 🔎 4. 서비스 확인 방법

## ✔ Kafka UI

[http://localhost:8085](http://localhost:8085)

* Topics → `citydata-raw`, `citydata-clean` 확인
* 프로듀서/컨슈머 정상 동작 여부 점검 가능

## ✔ Flink Dashboard

[http://localhost:8083](http://localhost:8083)

* Streaming Job 실행 상태 확인
* Running Jobs = 1 이면 정상 동작

## ✔ PostgreSQL / Adminer

[http://localhost:8082](http://localhost:8082)

* DB 접속 정보

  * **System**: PostgreSQL
  * **Server**: postgres
  * **User**: myuser
  * **Password**: mypassword
  * **Database**: citydata

## ✔ Airflow Web UI

[http://localhost:8080](http://localhost:8080)

* ID: admin, PW: admin
* DAG: `pg_to_hdfs_weekly_backup` 확인
* ON 으로 활성화하면 매주 자동 백업

## ✔ HDFS NameNode UI

[http://localhost:9870](http://localhost:9870)

* `/citydata/history/` 경로에 백업 파일이 쌓이는지 확인

---

# 🛑 5. 종료

일반 종료:

```bash
docker compose down
```

완전 초기화(❗데이터 삭제됨):

```bash
docker compose down -v
```

---

# 🎉 완료

이제 Frontend ↔ Django ↔ PostgreSQL ↔ Kafka ↔ Flink ↔ Airflow ↔ HDFS가 완전히 연결된 **엔드투엔드(End-to-End) 데이터 파이프라인 환경**이 구성되었습니다.
