# backend-pjt/hangang/services/elasticsearch_indexer.py

from hangang.services.elasticsearch_client import es, INDEX_NAME
from hangang.services.embedding import embed_document
from django.db import connection

def index_park_with_realtime(park):
    with connection.cursor() as cur:
        cur.execute("""
            SELECT
                live_congestion_level,
                temperature,
                live_population_min,
                live_population_max
            FROM citydata_processed
            WHERE place_name = %s
            LIMIT 1
        """, [park.name])

        row = cur.fetchone()

    if not row:
        return

    congestion, temp, pop_min, pop_max = row

    content = f"""
    {park.name}은 한강에 위치한 공원입니다.
    현재 혼잡도는 {congestion} 수준이며,
    기온은 {temp}도입니다.
    최근 인구 수는 {pop_min}~{pop_max}명입니다.
    """

    doc = {
        "name": park.name,
        "content": content,
        "embedding": embed_document(content),
    }

    es.index(
        index=INDEX_NAME,
        id=park.id,
        document=doc
    )
