from django import forms
from django.core.exceptions import ValidationError
from .models import Restaurant, MenuItem


class RestaurantForm(forms.ModelForm):
    class Meta:
        model = Restaurant
        fields = [
            'name', 'description', 'address', 'phone_number', 'email',
            'image', 'opening_time', 'closing_time', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'opening_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'closing_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        help_texts = {
            'opening_time': 'Format: HH:MM',
            'closing_time': 'Format: HH:MM',
            'image': 'Max size 5MB. JPEG/PNG only.',
        }

    def clean(self):
        cleaned = super().clean()
        opening = cleaned.get('opening_time')
        closing = cleaned.get('closing_time')
        phone = cleaned.get('phone_number')
        email = cleaned.get('email')
        image = cleaned.get('image')

        if opening and closing and not (opening < closing):
            self.add_error('opening_time', 'Opening time must be before closing time')
            self.add_error('closing_time', 'Closing time must be after opening time')

        if phone:
            import re
            if not re.fullmatch(r"^\d{10,15}$", phone):
                self.add_error('phone_number', 'Phone number must be 10-15 digits')

        if email and Restaurant.objects.filter(email=email).exclude(pk=self.instance.pk or None).exists():
            self.add_error('email', 'A restaurant with this email already exists')

        if image:
            if getattr(image, 'size', 0) > 5 * 1024 * 1024:
                self.add_error('image', 'Image size must be <= 5MB')
            content_type = getattr(image, 'content_type', '')
            if content_type not in ['image/jpeg', 'image/png']:
                self.add_error('image', 'Only JPEG and PNG formats are allowed')

        return cleaned


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = [
            'name', 'description', 'price', 'category', 'image',
            'is_available', 'is_vegetarian', 'preparation_time'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_vegetarian': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'preparation_time': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }
        help_texts = {
            'price': 'Enter amount in ₹',
            'preparation_time': 'In minutes',
            'image': 'Max size 5MB. JPEG/PNG only.',
        }

    def clean(self):
        cleaned = super().clean()
        price = cleaned.get('price')
        prep = cleaned.get('preparation_time')
        image = cleaned.get('image')

        if price is not None and price <= 0:
            self.add_error('price', 'Price must be greater than 0')
        if prep is not None and (prep <= 0 or prep >= 180):
            self.add_error('preparation_time', 'Preparation time must be between 1 and 179 minutes')

        if image:
            if getattr(image, 'size', 0) > 5 * 1024 * 1024:
                self.add_error('image', 'Image size must be <= 5MB')
            content_type = getattr(image, 'content_type', '')
            if content_type not in ['image/jpeg', 'image/png']:
                self.add_error('image', 'Only JPEG and PNG formats are allowed')
        return cleaned


class RestaurantSearchForm(forms.Form):
    search_query = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Search restaurants...'
    }))
    is_open_now = forms.BooleanField(required=False, label='Open Now', widget=forms.CheckboxInput(attrs={
        'class': 'form-check-input'
    }))
    min_rating = forms.DecimalField(required=False, min_value=0, max_value=5, decimal_places=1, widget=forms.NumberInput(attrs={
        'class': 'form-control', 'step': '0.5'
    }))
