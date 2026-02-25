FROM flink:1.17.1-scala_2.12

USER root

# 필수 패키지 + dos2unix 설치
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        python3 python3-pip curl wget ca-certificates dos2unix && \
    rm -rf /var/lib/apt/lists/*

# PyFlink & psycopg2 설치
RUN pip3 install --no-cache-dir apache-flink==1.17.1 psycopg2-binary

# Kafka Connector 설치
RUN wget -q https://repo.maven.apache.org/maven2/org/apache/flink/flink-connector-kafka/1.17.1/flink-connector-kafka-1.17.1.jar \
    -O /opt/flink/lib/flink-connector-kafka.jar && \
    wget -q https://repo1.maven.org/maven2/org/apache/kafka/kafka-clients/3.4.0/kafka-clients-3.4.0.jar \
    -O /opt/flink/lib/kafka-clients.jar

# 작업 디렉토리 생성
RUN mkdir -p /opt/flink/usrlib && mkdir -p /opt/flink/log && chown -R flink:flink /opt/flink

# submit.sh 복사
COPY submit.sh /opt/flink/submit.sh

# Windows CRLF → LF 변환 + 실행권한 부여
RUN dos2unix /opt/flink/submit.sh && \
    chmod +x /opt/flink/submit.sh && \
    chown flink:flink /opt/flink/submit.sh

# python symlink
RUN ln -sf /usr/bin/python3 /usr/bin/python

USER flink
