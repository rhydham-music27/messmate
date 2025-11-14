from django.contrib import messages
from django import forms
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView as DjangoLoginView, LogoutView as DjangoLogoutView, PasswordChangeView as DjangoPasswordChangeView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, UpdateView

from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm
from payments.models import Wallet
from .models import User

# Placeholder authentication and profile views. To be implemented in Phase 2.

class RegisterView(CreateView):
    model = User
    form_class = UserRegistrationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('accounts:profile')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('accounts:profile')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, 'Registration successful. Welcome to MessMate!')
        return response

    def get_success_url(self):
        return self.success_url

    def form_invalid(self, form):
        # Surface validation errors to the user
        for field, errors in form.errors.items():
            for err in errors:
                if field == forms.forms.NON_FIELD_ERRORS:
                    messages.error(self.request, err)
                else:
                    messages.error(self.request, f"{field}: {err}")
        return super().form_invalid(form)

class LoginView(DjangoLoginView):
    template_name = 'accounts/login.html'
    form_class = UserLoginForm
    redirect_authenticated_user = True
    success_url = reverse_lazy('accounts:profile')

    def form_valid(self, form):
        messages.success(self.request, 'Logged in successfully.')
        return super().form_valid(form)

    def get_success_url(self):
        return self.get_redirect_url() or str(self.success_url)

class LogoutView(DjangoLogoutView):
    template_name = 'accounts/logout.html'
    next_page = '/'

    def dispatch(self, request, *args, **kwargs):
        messages.success(request, 'You have been logged out successfully.')
        return super().dispatch(request, *args, **kwargs)

class ProfileView(LoginRequiredMixin, DetailView):
    model = User
    template_name = 'accounts/profile.html'

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Placeholders for future phases
        ctx['orders_count'] = 0
        try:
            wallet = self.request.user.wallet
            ctx['wallet_balance'] = wallet.get_balance()
        except Wallet.DoesNotExist:
            ctx['wallet_balance'] = None
        return ctx

class ProfileEditView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = 'accounts/edit_profile.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Your profile has been updated.')
        return super().form_valid(form)

class PasswordChangeView(LoginRequiredMixin, DjangoPasswordChangeView):
    template_name = 'accounts/change_password.html'
    success_url = reverse_lazy('accounts:profile')

    def form_valid(self, form):
        messages.success(self.request, 'Password changed successfully.')
        return super().form_valid(form)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for name, field in form.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
        return form
