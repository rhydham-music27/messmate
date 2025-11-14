from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('', views.CartView.as_view(), name='cart'),
    path('add/<int:menu_item_id>/', views.AddToCartView, name='add_to_cart'),
    path('update/<int:item_id>/', views.UpdateCartItemView, name='update_cart_item'),
    path('remove/<int:item_id>/', views.RemoveFromCartView, name='remove_from_cart'),
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('place/', views.PlaceOrderView, name='place_order'),
    path('confirmation/<int:pk>/', views.OrderConfirmationView.as_view(), name='order_confirmation'),
    path('history/', views.OrderHistoryView.as_view(), name='order_history'),
    path('<int:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
    # Phase 6: Restaurant Owner
    path('restaurant/orders/', views.RestaurantOrdersView.as_view(), name='restaurant_orders'),
    path('restaurant/orders/<int:pk>/', views.RestaurantOrderDetailView.as_view(), name='restaurant_order_detail'),
    path('restaurant/orders/<int:order_id>/update-status/', views.UpdateRestaurantOrderStatusView, name='update_restaurant_order_status'),
    # Phase 6: Delivery Personnel
    path('delivery/dashboard/', views.DeliveryDashboardView.as_view(), name='delivery_dashboard'),
    path('delivery/orders/<int:order_id>/update-status/', views.UpdateDeliveryStatusView, name='update_delivery_status'),
    # Phase 6: Student Tracking
    path('track/<int:pk>/', views.OrderTrackingView.as_view(), name='order_tracking'),
]
