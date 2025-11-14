from django.urls import path
from .views import WalletView, AddFundsView, PaymentHistoryView

app_name = 'payments'

urlpatterns = [
    path('wallet/', WalletView.as_view(), name='wallet'),
    path('wallet/add-funds/', AddFundsView.as_view(), name='add_funds'),
    path('history/', PaymentHistoryView.as_view(), name='payment_history'),
]
