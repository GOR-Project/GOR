#!/bin/bash
# Flink JobManager가 켜질 때 자동으로 PyFlink job을 실행하기 위한 스크립트
# JobManager = Flink의 두뇌 / 메인 서버

# ---------------------------------------------------------
# Flink JobManager Start Script
# - Flink JobManager 실행
# - UI 준비될 때까지 대기
# - PyFlink job.py 자동 제출
# - JobManager 로그 follow
# ---------------------------------------------------------

# 1) Flink JobManager를 foreground로 실행해야 함
/docker-entrypoint.sh jobmanager &

# 2) UI 열릴 때까지 기다리기
# Flink가 완전히 뜰 때까지 기다리는 대기 코드
while ! curl -s http://localhost:8081 > /dev/null; do
    echo "Waiting for UI..."
    sleep 2
done

# 3) job 제출
flink run -py /opt/flink/usrlib/job.py

# 4) jobmanager 로그 follow
tail -f /opt/flink/log/*
