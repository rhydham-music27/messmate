from django import forms
from django.core.exceptions import ValidationError
from .models import Order


class CheckoutForm(forms.Form):
    delivery_address = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter your delivery address'}), required=True, help_text='Where should we deliver your order?')
    phone_number = forms.CharField(max_length=15, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your phone number'}), required=True, help_text='Contact number for delivery')
    payment_method = forms.ChoiceField(choices=Order.PaymentMethod.choices, widget=forms.RadioSelect(attrs={'class': 'form-check-input'}))
    special_instructions = forms.CharField(required=False, max_length=500, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any special requests? (Optional)'}), help_text='Any special requests? (Optional)')

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.user:
            addr = getattr(self.user, 'address', '')
            phone = getattr(self.user, 'phone_number', '')
            if addr:
                self.fields['delivery_address'].initial = addr
            if phone:
                self.fields['phone_number'].initial = phone

    def clean(self):
        cleaned = super().clean()
        phone = cleaned.get('phone_number', '')
        addr = cleaned.get('delivery_address', '')
        if not addr.strip():
            raise ValidationError({'delivery_address': 'Delivery address is required.'})
        if not phone or not phone.replace('+', '').replace('-', '').isdigit() or not (10 <= len(phone.replace('+', '').replace('-', '')) <= 15):
            raise ValidationError({'phone_number': 'Enter a valid phone number (10-15 digits).'})
        instr = cleaned.get('special_instructions') or ''
        if len(instr) > 500:
            raise ValidationError({'special_instructions': 'Instructions cannot exceed 500 characters.'})
        return cleaned


class UpdateCartItemForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=99, widget=forms.NumberInput(attrs={'class': 'form-control quantity-input', 'min': 1, 'max': 99}))


class AddToCartForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=99, initial=1, widget=forms.NumberInput(attrs={'class': 'form-control quantity-input', 'min': 1, 'max': 99}))


class RestaurantOrderStatusForm(forms.Form):
    STATUS_CHOICES = [
        (Order.Status.PREPARING, 'Preparing'),
        (Order.Status.READY, 'Ready'),
        (Order.Status.CANCELLED, 'Cancel Order'),
    ]
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        help_text='Update order preparation status'
    )
    notes = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Internal notes (optional)'}),
    )

    def clean_status(self):
        value = self.cleaned_data.get('status')
        allowed = {c[0] for c in self.STATUS_CHOICES}
        if value not in allowed:
            raise ValidationError('Invalid status for restaurant owner action.')
        return value


class DeliveryStatusForm(forms.Form):
    STATUS_CHOICES = [
        (Order.Status.OUT_FOR_DELIVERY, 'Out for delivery'),
        (Order.Status.DELIVERED, 'Delivered'),
    ]
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        help_text='Update delivery status'
    )

    def clean_status(self):
        value = self.cleaned_data.get('status')
        allowed = {c[0] for c in self.STATUS_CHOICES}
        if value not in allowed:
            raise ValidationError('Invalid status for delivery action.')
        return value


class OrderFilterForm(forms.Form):
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + list(Order.Status.choices),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search by order number or customer'})
    )

    def clean(self):
        cleaned = super().clean()
        d1 = cleaned.get('date_from')
        d2 = cleaned.get('date_to')
        if d1 and d2 and d1 > d2:
            raise ValidationError({'date_to': 'End date must be after start date.'})
        return cleaned
