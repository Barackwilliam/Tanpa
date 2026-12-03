from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        from . import context_processors, images

        context_processors.connect_signals()
        images.connect_signals()
