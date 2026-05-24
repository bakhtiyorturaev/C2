from django.apps import AppConfig


class AcademicsConfig(AppConfig):
    name = 'apps.academics'

    def ready(self):
        import apps.academics.signals
