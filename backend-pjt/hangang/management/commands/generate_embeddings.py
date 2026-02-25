# backend-pjt/hangang/management/commands/generate_embeddings.py

from django.core.management.base import BaseCommand
from hangang.models import Park
from openai import OpenAI
import numpy as np
import os

client = OpenAI(
    api_key=os.getenv("GMS_KEY"),  
    base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1"
)


def embed_text(text):
    res = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return res.data[0].embedding


class Command(BaseCommand):
    help = "Generate embeddings for all Park objects using SSAFY GMS Proxy"

    def handle(self, *args, **options):
        parks = Park.objects.all()

        for park in parks:
            text = f"{park.name}. {park.description or ''}"
            vector = embed_text(text)
            park.embedding = vector
            park.save()
            self.stdout.write(self.style.SUCCESS(f"Embedded: {park.name}"))
