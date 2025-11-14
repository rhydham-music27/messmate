from decimal import Decimal, ROUND_HALF_UP

from django import forms

from .models import Payment


class AddFundsForm(forms.Form):
    amount = forms.DecimalField(
        min_value=Decimal('1.00'),
        max_value=Decimal('10000.00'),
        decimal_places=2,
        required=True,
        help_text='Enter amount to add (₹1 - ₹10,000)'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].widget = forms.NumberInput(
            attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Enter amount'}
        )

    def clean_amount(self):
        amt = self.cleaned_data['amount']
        if amt <= 0:
            raise forms.ValidationError('Amount must be greater than zero.')
        if amt > Decimal('10000.00'):
            raise forms.ValidationError('Maximum top-up is ₹10,000.')
        # Quantize to 2 decimal places
        return amt.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


class PaymentFilterForm(forms.Form):
    payment_type = forms.ChoiceField(
        choices=[('', 'All Types')] + list(Payment.PaymentType.choices), required=False
    )
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + list(Payment.Status.choices), required=False
    )
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f"{css} form-control".strip()

    def clean(self):
        cleaned = super().clean()
        df = cleaned.get('date_from')
        dt = cleaned.get('date_to')
        if df and dt and df > dt:
            raise forms.ValidationError('Start date must be before end date.')
        return cleaned
