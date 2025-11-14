from django.contrib import admin
from .models import Review

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['customer', 'restaurant', 'rating', 'created_at', 'has_response']
    list_filter = ['rating', 'created_at', 'restaurant']
    search_fields = ['customer__username', 'customer__email', 'restaurant__name', 'comment', 'owner_response']
    readonly_fields = ['order', 'customer', 'restaurant', 'created_at', 'updated_at', 'responded_at']
    list_per_page = 50
    date_hierarchy = 'created_at'
    list_display_links = ['customer']

    fieldsets = (
        ('Review Info', {'fields': ('order', 'customer', 'restaurant', 'rating', 'comment', 'created_at')}),
        ('Owner Response', {'fields': ('owner_response', 'responded_at', 'updated_at')}),
    )

    actions = ['delete_selected_reviews']

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('customer', 'restaurant', 'order')

    def has_response(self, obj):
        return bool(obj.owner_response)
    has_response.short_description = 'Has Response'
    has_response.boolean = True

    def delete_selected_reviews(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f"Deleted {count} review(s).")
    delete_selected_reviews.short_description = 'Delete selected reviews'
