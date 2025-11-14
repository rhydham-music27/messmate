from django.views.generic import TemplateView
from django.shortcuts import redirect
from django.utils import timezone
from django.db.models import Count, Sum, Avg

from accounts.models import User
from restaurants.models import Restaurant, MenuItem
from orders.models import Order, OrderItem
from payments.models import Payment
from reviews.models import Review


class AnalyticsDashboardView(TemplateView):
    template_name = 'admin/analytics_dashboard.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_staff:
            return redirect('/admin/login/?next=/admin/analytics/')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        now = timezone.now()
        start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Initialize containers
        user_stats = {}
        restaurant_stats = {}
        order_stats = {}
        payment_stats = {}
        review_stats = {}
        popular_items = []

        # Users
        try:
            user_stats['total_users'] = User.objects.count()
            roles = User.objects.values('role').annotate(c=Count('id'))
            users_by_role = {r['role']: r['c'] for r in roles}
            user_stats['users_by_role'] = users_by_role
            user_stats['new_users_this_month'] = User.objects.filter(date_joined__gte=start_of_month).count()
            user_stats['active_users'] = User.objects.filter(last_login__gte=now - timezone.timedelta(days=30)).count()
        except Exception:
            user_stats['error'] = True

        # Restaurants
        try:
            restaurant_stats['total_restaurants'] = Restaurant.objects.count()
            restaurant_stats['active_restaurants'] = Restaurant.objects.filter(is_active=True).count()
            top_rated = Restaurant.objects.all().annotate(avg_rating=Avg('reviews__rating'), total_reviews=Count('reviews'))\
                .order_by('-avg_rating')[:5]
            restaurant_stats['top_rated_restaurants'] = top_rated
        except Exception:
            restaurant_stats['error'] = True

        # Orders
        try:
            order_stats['total_orders'] = Order.objects.count()
            by_status = Order.objects.values('status').annotate(c=Count('id'))
            order_stats['orders_by_status'] = {o['status']: o['c'] for o in by_status}
            order_stats['orders_today'] = Order.objects.filter(placed_at__gte=start_of_today).count()
            order_stats['orders_this_month'] = Order.objects.filter(placed_at__gte=start_of_month).count()
            delivered = Order.objects.filter(status='DELIVERED')
            total_revenue = delivered.aggregate(s=Sum('total_amount'))['s'] or 0
            order_stats['total_revenue'] = total_revenue
            delivered_count = delivered.count()
            order_stats['average_order_value'] = (total_revenue / delivered_count) if delivered_count else 0
        except Exception:
            order_stats['error'] = True

        # Payments
        try:
            payment_stats['total_transactions'] = Payment.objects.count()
            wallet_topups_total = Payment.objects.filter(payment_type='WALLET_TOPUP', status='COMPLETED')\
                .aggregate(s=Sum('amount'))['s'] or 0
            order_payments_total = Payment.objects.filter(payment_type='ORDER_PAYMENT', status='COMPLETED')\
                .aggregate(s=Sum('amount'))['s'] or 0
            pending_payments = Payment.objects.filter(status='PENDING').count()
            payment_stats['wallet_topups_total'] = wallet_topups_total
            payment_stats['order_payments_total'] = order_payments_total
            payment_stats['pending_payments'] = pending_payments
        except Exception:
            payment_stats['error'] = True

        # Reviews
        try:
            review_stats['total_reviews'] = Review.objects.count()
            review_stats['average_rating'] = Review.objects.aggregate(a=Avg('rating'))['a'] or 0
            review_stats['reviews_this_month'] = Review.objects.filter(created_at__gte=start_of_month).count()
            review_stats['restaurants_with_reviews'] = Review.objects.values('restaurant_id').distinct().count()
        except Exception:
            review_stats['error'] = True

        # Popular items
        try:
            popular = OrderItem.objects.select_related('menu_item', 'menu_item__restaurant')\
                .values('menu_item__name', 'menu_item__restaurant__name')\
                .annotate(order_count=Count('id'))\
                .order_by('-order_count')[:10]
            popular_items = list(popular)
        except Exception:
            popular_items = []

        ctx.update({
            'now': now,
            'user_stats': user_stats,
            'restaurant_stats': restaurant_stats,
            'order_stats': order_stats,
            'payment_stats': payment_stats,
            'review_stats': review_stats,
            'popular_items': popular_items,
        })
        return ctx
