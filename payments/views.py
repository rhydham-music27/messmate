from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import TemplateView, FormView, ListView

from .models import Wallet, Payment
from .forms import AddFundsForm, PaymentFilterForm


class WalletView(LoginRequiredMixin, TemplateView):
    template_name = 'payments/wallet.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        wallet, _ = Wallet.objects.get_or_create(user=self.request.user)
        recent = wallet.transactions.select_related('order').order_by('-created_at')[:5]

        # Fallback sums without importing Django aggregation utils here
        total_added_val = sum((p.amount for p in wallet.transactions.filter(
            payment_type=Payment.PaymentType.WALLET_TOPUP, status=Payment.Status.COMPLETED
        )), Decimal('0.00'))
        total_spent_val = sum((p.amount for p in wallet.transactions.filter(
            payment_type=Payment.PaymentType.ORDER_PAYMENT, status=Payment.Status.COMPLETED
        )), Decimal('0.00'))

        ctx.update({
            'wallet': wallet,
            'recent_transactions': recent,
            'total_added': total_added_val,
            'total_spent': total_spent_val,
        })
        return ctx


class AddFundsView(LoginRequiredMixin, FormView):
    template_name = 'payments/add_funds.html'
    form_class = AddFundsForm
    success_url = reverse_lazy('payments:wallet')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        wallet, _ = Wallet.objects.get_or_create(user=self.request.user)
        ctx['wallet'] = wallet
        return ctx

    def form_valid(self, form):
        amount = form.cleaned_data['amount']
        try:
            with transaction.atomic():
                wallet, _ = Wallet.objects.select_for_update().get_or_create(user=self.request.user)
                wallet.add_funds(amount)
                Payment.objects.create(
                    order=None,
                    wallet=wallet,
                    payment_method='WALLET',
                    amount=amount,
                    status=Payment.Status.COMPLETED,
                    payment_type=Payment.PaymentType.WALLET_TOPUP,
                    completed_at=timezone.now(),
                )
            messages.success(self.request, 'Funds added successfully!')
        except Exception:
            messages.error(self.request, 'Failed to add funds. Please try again.')
        return super().form_valid(form)


class PaymentHistoryView(LoginRequiredMixin, ListView):
    model = Payment
    template_name = 'payments/payment_history.html'
    context_object_name = 'payments'
    paginate_by = 20

    def get_queryset(self):
        wallet, _ = Wallet.objects.get_or_create(user=self.request.user)
        qs = Payment.objects.filter(wallet=wallet).select_related('order').order_by('-created_at')
        # Filters
        ptype = self.request.GET.get('payment_type')
        status = self.request.GET.get('status')
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        if ptype:
            qs = qs.filter(payment_type=ptype)
        if status:
            qs = qs.filter(status=status)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = PaymentFilterForm(self.request.GET or None)
        wallet, _ = Wallet.objects.get_or_create(user=self.request.user)
        qs = self.get_queryset()
        total_transactions = qs.count()
        total_in = sum((p.amount for p in qs if p.payment_type == Payment.PaymentType.WALLET_TOPUP), Decimal('0.00'))
        total_out = sum((p.amount for p in qs if p.payment_type == Payment.PaymentType.ORDER_PAYMENT), Decimal('0.00'))
        ctx.update({
            'filter_form': form,
            'wallet': wallet,
            'total_transactions': total_transactions,
            'total_amount_in': total_in,
            'total_amount_out': total_out,
        })
        return ctx
