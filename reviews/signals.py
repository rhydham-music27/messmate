from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Avg

from .models import Review
from restaurants.models import Restaurant


@receiver(post_save, sender=Review)
def update_restaurant_rating_on_save(sender, instance: Review, created, **kwargs):
    try:
        restaurant: Restaurant = instance.restaurant
        agg = Review.objects.filter(restaurant=restaurant).aggregate(avg_rating=Avg('rating'))
        avg = agg.get('avg_rating') or 0.0
        total = Review.objects.filter(restaurant=restaurant).count()
        Restaurant.objects.filter(pk=restaurant.pk).update(average_rating=avg, total_reviews=total)
    except Exception:
        # Silently ignore to avoid cascading failures in save hooks
        pass


@receiver(post_delete, sender=Review)
def update_restaurant_rating_on_delete(sender, instance: Review, **kwargs):
    try:
        restaurant: Restaurant = instance.restaurant
        agg = Review.objects.filter(restaurant=restaurant).aggregate(avg_rating=Avg('rating'))
        avg = agg.get('avg_rating') or 0.0
        total = Review.objects.filter(restaurant=restaurant).count()
        Restaurant.objects.filter(pk=restaurant.pk).update(average_rating=avg, total_reviews=total)
    except Exception:
        # Silently ignore to avoid cascading failures in delete hooks
        pass
