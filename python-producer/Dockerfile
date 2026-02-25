FROM python:3.10-slim

WORKDIR /app

RUN pip install requests kafka-python

COPY producer.py /app/

CMD ["python", "producer.py"]
