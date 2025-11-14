from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import timedelta

from accounts.models import User
from orders.models import Order
from restaurants.models import Restaurant

class Review(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='review')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='reviews')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=RATING_CHOICES)
    comment = models.TextField()
    owner_response = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['restaurant']),
            models.Index(fields=['customer']),
            models.Index(fields=['rating']),
        ]

    def __str__(self) -> str:
        user = getattr(self.customer, 'username', 'user')
        rest = getattr(self.restaurant, 'name', 'restaurant')
        return f"Review by {user} for {rest} - {self.rating} stars"

    def can_edit(self) -> bool:
        if not self.created_at:
            return True
        return timezone.now() - self.created_at < timedelta(hours=24)

    def add_owner_response(self, response: str):
        self.owner_response = response
        self.responded_at = timezone.now()
        self.save(update_fields=['owner_response', 'responded_at', 'updated_at'])

    def clean(self):
        errors = {}
        if self.rating is None or not (1 <= int(self.rating) <= 5):
            errors['rating'] = 'Rating must be between 1 and 5.'
        if not self.comment or len(self.comment.strip()) < 10:
            errors['comment'] = 'Comment must be at least 10 characters.'

        if self.order:
            if self.order.status != Order.Status.DELIVERED:
                errors['order'] = 'You can only review delivered orders.'
            if self.customer and self.order.customer_id != self.customer_id:
                errors['customer'] = 'Customer must match the order customer.'
            if self.restaurant and self.order.restaurant_id != self.restaurant_id:
                errors['restaurant'] = 'Restaurant must match the order restaurant.'

        if errors:
            raise ValidationError(errors)

