from django.apps import AppConfig


class AgendaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'agenda'
    verbose_name = 'Agenda'

    def ready(self):
        from .pantallas import signals  # noqa: F401  (avisos a partir de lo que ocurre en Actividades)
