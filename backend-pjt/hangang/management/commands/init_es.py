# backend-pjt/hangang/management/commands/init_es.py

from django.core.management.base import BaseCommand
from elasticsearch import Elasticsearch
from django.db import connection, transaction
from hangang.models import Park
from hangang.services.embedding import embed_document

ES_HOST = "http://elasticsearch:9200"
INDEX_NAME = "hangang"

IMAGE_MAP = {
    "망원한강공원": "mangwon.jpg",
    "뚝섬한강공원": "dduksum.jpg",
    "여의도한강공원": "yeouido.jpg",
    "반포한강공원": "banpo.jpg",
    "잠실한강공원": "jamsil.jpg",
    "광나루한강공원": "gwangnaru.jpg",
    "난지한강공원": "nanji.jpg",
    "이촌한강공원": "ichon.png",
    "잠원한강공원": "jamwon.jpg",
    "양화한강공원": "yanghwa.jpg",
    "강서한강공원": "gangseo.jpg",
    "노들섬": "nodle.png",
}

class Command(BaseCommand):
    help = "Initialize Elasticsearch index for Hangang parks"

    def handle(self, *args, **options):
        es = Elasticsearch([ES_HOST])

        # =========================
        # 1️⃣ 인덱스 재생성
        # =========================
        if es.indices.exists(index=INDEX_NAME):
            es.indices.delete(index=INDEX_NAME)

        settings = {
            "settings": {
                "index": {
                    "max_ngram_diff": 20
                },
                "analysis": {
                    "analyzer": {
                        "korean_index": {
                            "tokenizer": "nori_tokenizer"
                        },
                        "korean_search": {
                            "tokenizer": "nori_tokenizer"
                        },
                        "autocomplete": {
                            "tokenizer": "autocomplete_tokenizer",
                            "filter": ["lowercase"]
                        }
                    },
                    "tokenizer": {
                        "autocomplete_tokenizer": {
                            "type": "edge_ngram",
                            "min_gram": 2,
                            "max_gram": 20,
                            "token_chars": ["letter"]
                        }
                    }
                }
            },
            "mappings": {
                "properties": {
                    "name": {
                        "type": "text",
                        "analyzer": "korean_index",
                        "search_analyzer": "korean_search",
                        "fields": {
                            "keyword": {"type": "keyword"},
                            "autocomplete": {
                                "type": "text",
                                "analyzer": "autocomplete",
                                "search_analyzer": "standard"
                            }
                        }
                    },
                    "content": {
                        "type": "text",
                        "analyzer": "korean_index"
                    },
                    "embedding": {
                        "type": "dense_vector",
                        "dims": 1536,
                        "index": True,
                        "similarity": "cosine"
                    }
                }
            }
        }



        es.indices.create(index=INDEX_NAME, body=settings)
        self.stdout.write(self.style.SUCCESS("ES index created"))

        # =========================
        # 2️⃣ citydata 기준으로 hangang_park 자동 보정
        # =========================
        with connection.cursor() as cur:
            cur.execute("""
                SELECT DISTINCT place_name
                FROM citydata_processed
            """)
            places = cur.fetchall()

        with transaction.atomic():
            for (place_name,) in places:
                Park.objects.get_or_create(
                    name=place_name,
                    defaults={
                        "image_url": IMAGE_MAP.get(place_name, "default.jpg")
                    }
                )

        self.stdout.write(
            self.style.SUCCESS(f"Synced {len(places)} parks into hangang_park")
        )

        # =========================
        # 3️⃣ ES 색인
        # =========================
        with connection.cursor() as cur:
            cur.execute("""
                SELECT
                    p.id,
                    p.name,
                    COALESCE(p.description, '') as description,
                    c.temperature,
                    c.live_congestion_level,
                    c.live_population_min,
                    c.live_population_max
                FROM hangang_park p
                JOIN citydata_processed c
                ON p.name = c.place_name
            """)
            rows = cur.fetchall()

        for park_id, name, desc, temp, congestion, pop_min, pop_max in rows:
            # RAG용 문서는 "서술형"으로
            content = (
                f"{name}은 한강에 위치한 공원입니다. "
                f"{desc} "
                f"(참고: 현재 혼잡도 {congestion}, 기온 {temp}도, "
                f"인구 {pop_min}~{pop_max}명 수준입니다.)"
            )

            es.index(
                index=INDEX_NAME,
                id=park_id,
                document={
                    "name": name,
                    "content": content,
                    # knn 검색을 위해 embedding 반드시 저장
                    "embedding": embed_document(content),
                    # 검색/필터에 쓸 실시간 필드는 그대로 저장
                    "temperature": temp,
                    "live_congestion_level": congestion,
                    "live_population_min": pop_min,
                    "live_population_max": pop_max,
                }
            )

        self.stdout.write(self.style.SUCCESS(f"Indexed {len(rows)} parks into Elasticsearch"))

