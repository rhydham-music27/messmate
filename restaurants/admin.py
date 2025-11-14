from django.contrib import admin
from .models import Restaurant, MenuItem


class MenuItemInline(admin.TabularInline):
    model = MenuItem
    fields = ['name', 'category', 'price', 'is_available', 'is_vegetarian']
    extra = 1


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'address', 'phone_number', 'is_active', 'average_rating', 'total_reviews', 'created_at']
    list_filter = ['is_active', 'created_at', 'average_rating']
    search_fields = ['name', 'description', 'address', 'owner__username', 'owner__email']
    readonly_fields = ['average_rating', 'total_reviews', 'created_at', 'updated_at']
    list_per_page = 25
    date_hierarchy = 'created_at'
    inlines = [MenuItemInline]

    fieldsets = (
        ('Basic Info', {'fields': ('name', 'description', 'owner')}),
        ('Contact', {'fields': ('address', 'phone_number', 'email')}),
        ('Media', {'fields': ('image',)}),
        ('Hours', {'fields': ('opening_time', 'closing_time')}),
        ('Status', {'fields': ('is_active',)}),
        ('Statistics', {'fields': ('average_rating', 'total_reviews')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['activate_restaurants', 'deactivate_restaurants']

    def activate_restaurants(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} restaurant(s) activated.")
    activate_restaurants.short_description = 'Activate selected restaurants'

    def deactivate_restaurants(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} restaurant(s) deactivated.")
    deactivate_restaurants.short_description = 'Deactivate selected restaurants'


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'restaurant', 'category', 'price', 'is_available', 'is_vegetarian', 'preparation_time', 'created_at']
    list_filter = ['category', 'is_available', 'is_vegetarian', 'restaurant', 'created_at']
    search_fields = ['name', 'description', 'restaurant__name']
    readonly_fields = ['created_at', 'updated_at']
    list_per_page = 50
    list_editable = ['is_available']

    fieldsets = (
        ('Basic Info', {'fields': ('restaurant', 'name', 'description', 'category')}),
        ('Pricing', {'fields': ('price',)}),
        ('Media', {'fields': ('image',)}),
        ('Availability', {'fields': ('is_available', 'is_vegetarian', 'preparation_time')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['mark_available', 'mark_unavailable']

    def mark_available(self, request, queryset):
        updated = queryset.update(is_available=True)
        self.message_user(request, f"{updated} item(s) marked available.")
    mark_available.short_description = 'Mark selected items as available'

    def mark_unavailable(self, request, queryset):
        updated = queryset.update(is_available=False)
        self.message_user(request, f"{updated} item(s) marked unavailable.")
    mark_unavailable.short_description = 'Mark selected items as unavailable'
