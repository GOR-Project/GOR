FROM docker.elastic.co/elasticsearch/elasticsearch:8.12.0

# Nori Plugin 설치
RUN elasticsearch-plugin install analysis-nori

# 보안 비활성화 (비밀번호 요구 안함)
ENV xpack.security.enabled=false
ENV discovery.type=single-node
