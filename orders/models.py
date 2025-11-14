from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
import random

from accounts.models import User
from restaurants.models import MenuItem, Restaurant


class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='carts')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Shopping Cart'
        verbose_name_plural = 'Shopping Carts'
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(fields=['user'], name='unique_cart_per_user')
        ]

    def __str__(self):
        return f"Cart for {self.user.username}"

    def get_total_price(self) -> Decimal:
        return sum((item.get_subtotal() for item in self.items.select_related('menu_item')), Decimal('0.00'))

    def get_item_count(self) -> int:
        return sum((item.quantity for item in self.items.all()), 0)

    def clear_cart(self):
        self.items.all().delete()

    def get_restaurant(self):
        first = self.items.select_related('menu_item__restaurant').first()
        return first.menu_item.restaurant if first else None

    def is_empty(self) -> bool:
        return not self.items.exists()


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Cart Item'
        verbose_name_plural = 'Cart Items'
        ordering = ['added_at']
        constraints = [
            models.UniqueConstraint(fields=['cart', 'menu_item'], name='unique_cart_menu_item')
        ]

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"

    def clean(self):
        if self.quantity <= 0:
            raise ValidationError({'quantity': 'Quantity must be greater than 0.'})
        if hasattr(self.menu_item, 'is_available') and not self.menu_item.is_available:
            raise ValidationError('This item is currently unavailable.')

    def get_subtotal(self) -> Decimal:
        return (self.menu_item.price or Decimal('0.00')) * self.quantity

    def update_quantity(self, new_quantity: int):
        self.quantity = max(1, int(new_quantity))
        self.full_clean()
        self.save(update_fields=['quantity'])

    def increment_quantity(self):
        self.quantity += 1
        self.full_clean()
        self.save(update_fields=['quantity'])

    def decrement_quantity(self):
        if self.quantity > 1:
            self.quantity -= 1
            self.full_clean()
            self.save(update_fields=['quantity'])


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = 'PLACED', 'Placed'
        PREPARING = 'PREPARING', 'Preparing'
        READY = 'READY', 'Ready'
        OUT_FOR_DELIVERY = 'OUT_FOR_DELIVERY', 'Out for Delivery'
        DELIVERED = 'DELIVERED', 'Delivered'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class PaymentMethod(models.TextChoices):
        CASH = 'CASH', 'Cash'
        WALLET = 'WALLET', 'Wallet'

    order_number = models.CharField(max_length=20, unique=True, editable=False)
    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='orders')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLACED)
    delivery_address = models.TextField()
    delivery_personnel = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deliveries')
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    special_instructions = models.TextField(blank=True)
    placed_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
        ordering = ['-placed_at']
        indexes = [
            models.Index(fields=['order_number']),
            models.Index(fields=['customer']),
            models.Index(fields=['restaurant']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"Order {self.order_number} - {self.customer.username}"

    @classmethod
    def generate_order_number(cls) -> str:
        today = timezone.now().strftime('%Y%m%d')
        suffix = f"{random.randint(0, 99999):05d}"
        return f"ORD-{today}-{suffix}"

    def calculate_total(self) -> Decimal:
        items_total = sum((item.calculate_subtotal() for item in self.items.all()), Decimal('0.00'))
        total = items_total + (self.delivery_fee or Decimal('0.00')) + (self.tax_amount or Decimal('0.00')) - (self.discount_amount or Decimal('0.00'))
        return total.quantize(Decimal('0.01'))

    def update_status(self, new_status: str):
        self.status = new_status
        self.save(update_fields=['status'])

    def can_cancel(self) -> bool:
        return self.status == self.Status.PLACED

    def get_items_count(self) -> int:
        return sum((item.quantity for item in self.items.all()), 0)

    def save(self, *args, **kwargs):
        if not self.order_number:
            # Ensure uniqueness; attempt a few times
            for _ in range(5):
                candidate = self.generate_order_number()
                if not Order.objects.filter(order_number=candidate).exists():
                    self.order_number = candidate
                    break
        super().save(*args, **kwargs)
        # After initial save ensure total is accurate
        total = self.calculate_total()
        if self.total_amount != total:
            Order.objects.filter(pk=self.pk).update(total_amount=total)
            self.total_amount = total


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, related_name='order_items')
    quantity = models.PositiveIntegerField()
    price_at_purchase = models.DecimalField(max_digits=8, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'
        ordering = ['id']

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name} (Order {self.order.order_number})"

    def calculate_subtotal(self) -> Decimal:
        return (self.price_at_purchase or Decimal('0.00')) * self.quantity

    def clean(self):
        if self.quantity <= 0:
            raise ValidationError({'quantity': 'Quantity must be greater than 0.'})

    def save(self, *args, **kwargs):
        if not self.subtotal:
            self.subtotal = self.calculate_subtotal()
        super().save(*args, **kwargs)
