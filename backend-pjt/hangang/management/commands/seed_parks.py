# backend-pjt/hangang/management/commands/seed_parks.py

from django.core.management.base import BaseCommand
from hangang.models import Park

class Command(BaseCommand):
    help = "Seed Hangang parks with image_url"

    def handle(self, *args, **options):
        image_map = {
            "뚝섬한강공원": "/dduksum.jpg",
            "이촌한강공원": "/ichon.png",
            "반포한강공원": "/banpo.jpg",
            "노들섬": "/nodle.png",
            "강서한강공원": "/gangseo.jpg",
            "광나루한강공원": "/gwangnaru.jpg",
            "잠원한강공원": "/jamwon.jpg",
            "잠실한강공원": "/jamsil.jpg",
            "양화한강공원": "/yanghwa.jpg",
            "난지한강공원": "/nanji.jpg",
            "여의도한강공원": "/yeido.jpg",
            "망원한강공원": "/mangwon.jpg",
        }

        created = 0
        updated = 0

        for name, image_url in image_map.items():
            park, is_created = Park.objects.get_or_create(
                name=name,
                defaults={"image_url": image_url}
            )
            if not is_created:
                if park.image_url != image_url:
                    park.image_url = image_url
                    park.save()
                    updated += 1
            else:
                created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Park seed complete (created={created}, updated={updated})"
            )
        )
