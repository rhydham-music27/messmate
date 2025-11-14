from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import User
from .models import Wallet


@receiver(post_save, sender=User)
def create_user_wallet(sender, instance: User, created: bool, **kwargs):
    if not created:
        return
    try:
        Wallet.objects.get_or_create(user=instance)
    except Exception:
        # Fail silently to avoid blocking user creation
        pass
