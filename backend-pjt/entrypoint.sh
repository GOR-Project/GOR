#!/bin/bash
set -e

export DJANGO_SETTINGS_MODULE=GOR.settings

echo "Waiting for PostgreSQL..."
python << EOF
import time
import psycopg2
import os
while True:
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=5432
        )
        conn.close()
        print("✔ PostgreSQL ready!")
        break
    except Exception as e:
        print("Postgres not ready:", e)
        time.sleep(2)
EOF
echo "PostgreSQL is ready!"

echo "Waiting for Elasticsearch..."
until curl -s http://elasticsearch:9200 >/dev/null 2>&1; do
  echo "Elasticsearch is not ready yet..."
  sleep 2
done
echo "Elasticsearch is ready!"

# Run makemigrations
python manage.py makemigrations --noinput

# Run migrate
python manage.py migrate --noinput

# Init park embeddings
echo "Initializing park descriptions & embeddings..."
python manage.py init_park_embeddings

# Run seed data
python manage.py seed_parks

# Robust auto-init ES: Retry 10 times
echo "Initializing Elasticsearch index..."
MAX_RETRIES=10
COUNT=1

while [ $COUNT -le $MAX_RETRIES ]
do
  if python manage.py init_es; then
    echo "init_es succeeded!"
    break
  fi

  echo "init_es failed... retrying ($COUNT/$MAX_RETRIES)"
  COUNT=$((COUNT+1))
  sleep 2
done

if [ $COUNT -gt $MAX_RETRIES ]; then
  echo "ERROR: init_es failed after $MAX_RETRIES attempts."
fi

python manage.py runserver 0.0.0.0:8000
