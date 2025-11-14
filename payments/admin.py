from django.contrib import admin
from django.utils import timezone

from .models import Wallet, Payment


class PaymentInline(admin.TabularInline):
    model = Payment
    fields = ['transaction_id', 'payment_type', 'payment_method', 'amount', 'status', 'created_at']
    readonly_fields = ['transaction_id', 'created_at']
    extra = 0


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['user', 'balance', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('User Info', {'fields': ('user',)}),
        ('Balance', {'fields': ('balance',)}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )
    list_per_page = 50
    inlines = [PaymentInline]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')

    @admin.action(description='Reset selected wallet balances to 0')
    def reset_balance(self, request, queryset):
        for wallet in queryset:
            wallet.balance = wallet.balance.__class__('0.00')
            wallet.save(update_fields=['balance', 'updated_at'])

    actions = ['reset_balance']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'wallet', 'order', 'payment_type', 'payment_method', 'amount', 'status', 'created_at']
    list_filter = ['payment_type', 'payment_method', 'status', 'created_at']
    search_fields = ['transaction_id', 'wallet__user__username', 'order__order_number']
    readonly_fields = ['transaction_id', 'created_at', 'completed_at']
    fieldsets = (
        ('Transaction Info', {'fields': ('transaction_id', 'payment_type', 'payment_method', 'amount', 'status')}),
        ('Related', {'fields': ('wallet', 'order')}),
        ('Timestamps', {'fields': ('created_at', 'completed_at')}),
    )
    list_per_page = 50
    date_hierarchy = 'created_at'
    list_editable = ['status']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('wallet__user', 'order')

    @admin.action(description='Mark selected payments as COMPLETED')
    def mark_completed(self, request, queryset):
        queryset.update(status=Payment.Status.COMPLETED, completed_at=timezone.now())

    @admin.action(description='Mark selected payments as FAILED')
    def mark_failed(self, request, queryset):
        queryset.update(status=Payment.Status.FAILED)

    actions = ['mark_completed', 'mark_failed']
