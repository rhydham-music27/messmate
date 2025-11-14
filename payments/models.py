from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
import random

from accounts.models import User
from orders.models import Order


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Wallet'
        verbose_name_plural = 'Wallets'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Wallet for {self.user.username} - ₹{self.balance}"

    def clean(self):
        if self.balance is not None and self.balance < 0:
            raise ValidationError({'balance': 'Balance cannot be negative.'})

    def add_funds(self, amount: Decimal):
        if amount is None or amount <= 0:
            raise ValidationError('Amount must be greater than zero.')
        self.balance = (self.balance or Decimal('0.00')) + Decimal(amount)
        self.full_clean()
        self.save(update_fields=['balance', 'updated_at'])

    def deduct_funds(self, amount: Decimal):
        if amount is None or amount <= 0:
            raise ValidationError('Amount must be greater than zero.')
        if (self.balance or Decimal('0.00')) < Decimal(amount):
            raise ValidationError('Insufficient wallet balance.')
        self.balance = self.balance - Decimal(amount)
        self.full_clean()
        self.save(update_fields=['balance', 'updated_at'])

    def get_balance(self) -> Decimal:
        return self.balance or Decimal('0.00')

    def has_sufficient_balance(self, amount: Decimal) -> bool:
        try:
            return (self.balance or Decimal('0.00')) >= Decimal(amount)
        except Exception:
            return False


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'
        REFUNDED = 'REFUNDED', 'Refunded'

    class PaymentType(models.TextChoices):
        ORDER_PAYMENT = 'ORDER_PAYMENT', 'Order Payment'
        WALLET_TOPUP = 'WALLET_TOPUP', 'Wallet Top-up'
        REFUND = 'REFUND', 'Refund'

    transaction_id = models.CharField(max_length=30, unique=True, editable=False)
    order = models.ForeignKey(
        Order, on_delete=models.PROTECT, null=True, blank=True, related_name='payments'
    )
    wallet = models.ForeignKey(
        Wallet, on_delete=models.PROTECT, null=True, blank=True, related_name='transactions'
    )
    payment_method = models.CharField(max_length=10, choices=Order.PaymentMethod.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_type = models.CharField(max_length=20, choices=PaymentType.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['transaction_id']),
            models.Index(fields=['order']),
            models.Index(fields=['wallet']),
            models.Index(fields=['status']),
        ]

    def __str__(self) -> str:
        return f"Payment {self.transaction_id} - ₹{self.amount}"

    def clean(self):
        if self.amount is None or self.amount <= 0:
            raise ValidationError({'amount': 'Amount must be greater than zero.'})
        # Ensure relation presence based on type
        if self.payment_type == self.PaymentType.ORDER_PAYMENT:
            if not self.order:
                raise ValidationError({'order': 'Order is required for order payments.'})
            if not self.wallet:
                raise ValidationError({'wallet': 'Wallet reference required for order payments.'})
        elif self.payment_type == self.PaymentType.WALLET_TOPUP:
            if not self.wallet:
                raise ValidationError({'wallet': 'Wallet is required for top-ups.'})
        elif self.payment_type == self.PaymentType.REFUND:
            if not self.order or not self.wallet:
                raise ValidationError('Refunds require both order and wallet.')

    @classmethod
    def generate_transaction_id(cls) -> str:
        date_part = timezone.now().strftime('%Y%m%d')
        rand_part = f"{random.randint(0, 99999):05d}"
        return f"TXN-{date_part}-{rand_part}"

    def mark_completed(self):
        self.status = self.Status.COMPLETED
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'completed_at'])

    def mark_failed(self):
        self.status = self.Status.FAILED
        self.save(update_fields=['status'])

    def process_refund(self):
        if self.payment_type != self.PaymentType.ORDER_PAYMENT:
            raise ValidationError('Only order payments can be refunded via wallet.')
        if not self.wallet:
            raise ValidationError('Wallet is required for refund processing.')
        # Add funds back
        self.wallet.add_funds(self.amount)
        self.status = self.Status.REFUNDED
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'completed_at'])

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            # Ensure uniqueness
            for _ in range(5):
                tid = self.generate_transaction_id()
                if not Payment.objects.filter(transaction_id=tid).exists():
                    self.transaction_id = tid
                    break
        super().save(*args, **kwargs)
