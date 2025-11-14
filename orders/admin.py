from django.contrib import admin
from django.utils import timezone
from .models import Cart, CartItem, Order, OrderItem

# Placeholder admin registrations for orders app. To be implemented in Phase 4.

class CartItemInline(admin.TabularInline):
    model = CartItem
    fields = ['menu_item', 'quantity', 'added_at']
    readonly_fields = ['added_at']
    extra = 0

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'get_item_count', 'get_total_price', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [CartItemInline]
    list_per_page = 25

    def get_item_count(self, obj):
        return obj.get_item_count()
    get_item_count.short_description = 'Items'

    def get_total_price(self, obj):
        return obj.get_total_price()
    get_total_price.short_description = 'Total Price'

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    fields = ['menu_item', 'quantity', 'price_at_purchase', 'subtotal']
    readonly_fields = ['subtotal']
    extra = 0

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'customer', 'restaurant', 'status', 'delivery_personnel', 'payment_method', 'total_amount', 'placed_at']
    list_filter = ['status', 'payment_method', 'placed_at', 'restaurant', 'delivery_personnel']
    search_fields = ['order_number', 'customer__username', 'customer__email', 'restaurant__name', 'delivery_personnel__username']
    readonly_fields = ['order_number', 'placed_at', 'updated_at', 'delivered_at']
    list_editable = ['status']
    list_per_page = 50
    date_hierarchy = 'placed_at'
    inlines = [OrderItemInline]

    fieldsets = (
        ('Order Info', {'fields': ('order_number', 'customer', 'restaurant', 'status')}),
        ('Delivery', {'fields': ('delivery_address', 'delivery_personnel', 'delivered_at')}),
        ('Payment', {'fields': ('payment_method', 'total_amount', 'delivery_fee', 'tax_amount', 'discount_amount')}),
        ('Additional', {'fields': ('special_instructions',)}),
        ('Timestamps', {'fields': ('placed_at', 'updated_at')}),
    )

    actions = ['mark_as_placed', 'mark_as_preparing', 'mark_as_ready', 'mark_as_out_for_delivery', 'mark_as_delivered']

    def mark_as_placed(self, request, queryset):
        updated = queryset.update(status=Order.Status.PLACED)
        self.message_user(request, f"{updated} order(s) marked as PLACED")
    mark_as_placed.short_description = 'Mark selected orders as PLACED'

    def mark_as_preparing(self, request, queryset):
        updated = queryset.update(status=Order.Status.PREPARING)
        self.message_user(request, f"{updated} order(s) marked as PREPARING")
    mark_as_preparing.short_description = 'Mark selected orders as PREPARING'

    def mark_as_ready(self, request, queryset):
        updated = queryset.update(status=Order.Status.READY)
        self.message_user(request, f"{updated} order(s) marked as READY")
    mark_as_ready.short_description = 'Mark selected orders as READY'

    def mark_as_out_for_delivery(self, request, queryset):
        updated = queryset.update(status=Order.Status.OUT_FOR_DELIVERY)
        self.message_user(request, f"{updated} order(s) marked as OUT FOR DELIVERY")
    mark_as_out_for_delivery.short_description = 'Mark selected orders as OUT FOR DELIVERY'

    def mark_as_delivered(self, request, queryset):
        updated = queryset.update(status=Order.Status.DELIVERED, delivered_at=timezone.now())
        self.message_user(request, f"{updated} order(s) marked as DELIVERED")
    mark_as_delivered.short_description = 'Mark selected orders as DELIVERED'

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'menu_item', 'quantity', 'price_at_purchase', 'subtotal']
    search_fields = ['order__order_number', 'menu_item__name']
