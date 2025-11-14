from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from accounts.models import User


class Restaurant(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField()
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name='restaurants')
    address = models.TextField()
    phone_number = models.CharField(max_length=15)
    email = models.EmailField()
    image = models.ImageField(upload_to='restaurant_images/', blank=True, null=True)
    opening_time = models.TimeField()
    closing_time = models.TimeField()
    is_active = models.BooleanField(default=True)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
    total_reviews = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-average_rating', 'name']
        indexes = [
            models.Index(fields=['owner']),
            models.Index(fields=['is_active']),
        ]
        verbose_name = 'Restaurant'
        verbose_name_plural = 'Restaurants'

    def __str__(self) -> str:
        return self.name

    def calculate_average_rating(self):
        from django.db.models import Avg
        agg = self.reviews.aggregate(avg_rating=Avg('rating'))
        avg = agg.get('avg_rating') or 0.0
        self.average_rating = avg
        self.total_reviews = self.reviews.count()
        self.save(update_fields=['average_rating', 'total_reviews'])
        return avg

    def is_open(self) -> bool:
        now = timezone.localtime().time()
        if self.opening_time < self.closing_time:
            return self.opening_time <= now <= self.closing_time
        # Handles overnight ranges (e.g., 20:00 to 04:00)
        return now >= self.opening_time or now <= self.closing_time

    def get_menu_items(self):
        return self.menu_items.filter(is_available=True)


class MenuItem(models.Model):
    class Category(models.TextChoices):
        APPETIZER = 'APPETIZER', _('Appetizer')
        MAIN_COURSE = 'MAIN_COURSE', _('Main Course')
        DESSERT = 'DESSERT', _('Dessert')
        BEVERAGE = 'BEVERAGE', _('Beverage')
        SNACK = 'SNACK', _('Snack')

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='menu_items')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    category = models.CharField(max_length=20, choices=Category.choices)
    image = models.ImageField(upload_to='menu_item_images/', blank=True, null=True)
    is_available = models.BooleanField(default=True)
    is_vegetarian = models.BooleanField(default=False)
    preparation_time = models.PositiveIntegerField(default=15)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['restaurant']),
            models.Index(fields=['is_available']),
            models.Index(fields=['category']),
        ]
        verbose_name = 'Menu Item'
        verbose_name_plural = 'Menu Items'

    def __str__(self) -> str:
        return f"{self.name} - {self.restaurant.name}"

    def get_display_price(self) -> str:
        return f"₹{self.price:.2f}"

    def mark_unavailable(self):
        self.is_available = False
        self.save(update_fields=['is_available'])

    def clean(self):
        errors = {}
        if self.price is not None and self.price <= 0:
            errors['price'] = _('Price must be greater than 0')
        if self.preparation_time is not None and self.preparation_time <= 0:
            errors['preparation_time'] = _('Preparation time must be greater than 0')
        if errors:
            raise ValidationError(errors)

