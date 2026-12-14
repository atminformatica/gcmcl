from django.apps import AppConfig


class GcmsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'gcms'

    def ready(self):
        import gcms.signals
