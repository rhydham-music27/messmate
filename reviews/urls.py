from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('submit/<int:order_id>/', views.SubmitReviewView.as_view(), name='submit_review'),
    path('edit/<int:pk>/', views.EditReviewView.as_view(), name='edit_review'),
    path('delete/<int:pk>/', views.DeleteReviewView.as_view(), name='delete_review'),
    path('restaurant/<int:restaurant_id>/', views.RestaurantReviewsView.as_view(), name='restaurant_reviews'),
    path('respond/<int:review_id>/', views.AddOwnerResponseView, name='add_owner_response'),
]
