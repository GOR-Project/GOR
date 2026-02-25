FROM python:3.10

WORKDIR /app

# requirements 설치
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# 프로젝트 전체 복사
COPY . /app/

# entrypoint.sh 복사 및 자동 변환 + 권한 부여
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]