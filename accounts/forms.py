from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from .models import User

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(required=False, max_length=15)

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name', 'phone_number', 'role', 'password1', 'password2'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Limit role choices for public registration
        allowed_roles = [User.Role.STUDENT, User.Role.RESTAURANT_OWNER]
        self.fields['role'].choices = [c for c in self.fields['role'].choices if c[0] in allowed_roles]
        for field_name, field in self.fields.items():
            if hasattr(field.widget, 'attrs'):
                field.widget.attrs.update({'class': 'form-control'})
        self.fields['password1'].widget.attrs.update({'placeholder': 'Password'})
        self.fields['password2'].widget.attrs.update({'placeholder': 'Confirm Password'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('A user with this email already exists.')
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if phone and not forms.RegexField(r'^[0-9+\-\s]+$').regex.match(phone):
            raise ValidationError('Enter a valid phone number.')
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data.get('first_name', '')
        user.last_name = self.cleaned_data.get('last_name', '')
        user.phone_number = self.cleaned_data.get('phone_number', '')
        user.role = self.cleaned_data.get('role', User.Role.STUDENT)
        if commit:
            user.save()
        return user

class UserLoginForm(AuthenticationForm):
    remember_me = forms.BooleanField(required=False, initial=False)

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Username'})
        self.fields['password'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})

class UserProfileForm(forms.ModelForm):
    profile_picture = forms.ImageField(required=False, help_text='JPEG/PNG, max 5MB')

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'address', 'profile_picture']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for _, field in self.fields.items():
            if hasattr(field.widget, 'attrs'):
                field.widget.attrs.update({'class': 'form-control'})
        if 'address' in self.fields:
            self.fields['address'].widget = forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})

    def clean_profile_picture(self):
        pic = self.cleaned_data.get('profile_picture')
        if not pic:
            return pic
        if pic.size > 5 * 1024 * 1024:
            raise ValidationError('Profile picture must be under 5MB.')
        valid_types = ['image/jpeg', 'image/png']
        if hasattr(pic, 'content_type') and pic.content_type not in valid_types:
            raise ValidationError('Only JPEG and PNG images are allowed.')
        return pic
