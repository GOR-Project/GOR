FROM python:3.10-slim

WORKDIR /app

RUN pip install --no-cache-dir psycopg2-binary kafka-python

COPY consumer.py /app/

CMD ["python", "consumer.py"]
