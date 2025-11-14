from django.urls import path
from . import views

app_name = 'restaurants'

urlpatterns = [
    # Public
    path('', views.RestaurantListView.as_view(), name='restaurant_list'),
    path('<int:pk>/', views.RestaurantDetailView.as_view(), name='restaurant_detail'),

    # Owner
    path('dashboard/', views.OwnerDashboardView.as_view(), name='owner_dashboard'),
    path('create/', views.RestaurantCreateView.as_view(), name='restaurant_create'),
    path('<int:pk>/edit/', views.RestaurantUpdateView.as_view(), name='restaurant_edit'),
    path('<int:pk>/delete/', views.RestaurantDeleteView.as_view(), name='restaurant_delete'),

    # Menu management
    path('<int:restaurant_pk>/menu/', views.MenuManagementView.as_view(), name='menu_management'),
    path('<int:restaurant_pk>/menu/add/', views.MenuItemCreateView.as_view(), name='menuitem_create'),
    path('<int:restaurant_pk>/menu/<int:pk>/edit/', views.MenuItemUpdateView.as_view(), name='menuitem_edit'),
    path('<int:restaurant_pk>/menu/<int:pk>/delete/', views.MenuItemDeleteView.as_view(), name='menuitem_delete'),
]
