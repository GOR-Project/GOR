# PostgreSQL

PostgreSQL은 이 프로젝트에서 **실시간 서비스용 저장소이자 배치 분석의 원천 데이터** 역할을 한다.

## 이 프로젝트에서의 책임
1. 최신 상태 데이터 제공 (citydata_processed)
2. 전체 히스토리 데이터 누적 (citydata_history)
3. 사용자 행동 로그 저장

## 테이블 분리 전략
- citydata_processed  
  → 실시간 조회 최적화 (UPSERT)
- citydata_history  
  → 배치 분석용 (INSERT-only)

## 의도적으로 하지 않은 것
- 대용량 장기 저장
- 무거운 집계 쿼리

## 이 구조의 장점
- 실시간 조회 성능 유지
- 분석 확장성 확보
- DB 부하 최소화
