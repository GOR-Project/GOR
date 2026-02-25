# backend-pjt/hangang/management/commands/init_park_embeddings.py

from django.core.management.base import BaseCommand
from hangang.models import Park
from hangang.services.embedding import embed_document

class Command(BaseCommand):
    help = "Initialize park descriptions and embeddings"

    def handle(self, *args, **options):
        for park in Park.objects.all():
            if not park.description:
                park.description = (
                    f"{park.name}은 한강에 위치한 대표적인 공원으로, "
                    f"산책과 여가 활동에 적합한 공간입니다."
                )

            if park.embedding is None or len(list(park.embedding)) == 0:
                park.embedding = embed_document(park.description)

            park.save()

        self.stdout.write(self.style.SUCCESS("Park embeddings initialized"))
