from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'payments'

    def ready(self):
        # Import signal handlers
        try:
            import payments.signals  # noqa: F401
        except Exception:
            # Do not raise at import time to avoid breaking migrations
            pass
