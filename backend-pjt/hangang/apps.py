from django.apps import AppConfig
import threading

class HangangConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'hangang'

    # def ready(self):
    #     # Import inside ready() to avoid Django app registry issues
    #     from .kafka_consumer import start_consumer_thread
    #     threading.Thread(target=start_consumer_thread, daemon=True).start()
