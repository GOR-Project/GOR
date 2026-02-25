# backend-pjt/hangang/services/elasticsearch_client.py

from elasticsearch import Elasticsearch

es = Elasticsearch(
    hosts=["http://elasticsearch:9200"],
    verify_certs=False
)

INDEX_NAME = "hangang"
