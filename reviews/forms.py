from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.RadioSelect(attrs={'class': 'form-check-input'}),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Share your experience with this restaurant...'
            }),
        }
        help_texts = {
            'rating': 'Rate your experience from 1 to 5 stars',
            'comment': 'Minimum 10 characters'
        }
        labels = {
            'rating': 'Your Rating',
            'comment': 'Your Review'
        }

    def clean_rating(self):
        val = self.cleaned_data.get('rating')
        if val is None or int(val) < 1 or int(val) > 5:
            raise forms.ValidationError('Please provide a rating between 1 and 5.')
        return val

    def clean_comment(self):
        txt = (self.cleaned_data.get('comment') or '').strip()
        if len(txt) < 10:
            raise forms.ValidationError('Please write at least 10 characters.')
        if len(txt) > 1000:
            raise forms.ValidationError('Please keep your review under 1000 characters.')
        return txt


class ReviewResponseForm(forms.Form):
    owner_response = forms.CharField(
        required=True,
        max_length=500,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Respond to this review...'
        }),
        help_text='Maximum 500 characters'
    )

    def clean_owner_response(self):
        txt = (self.cleaned_data.get('owner_response') or '').strip()
        if len(txt) < 10:
            raise forms.ValidationError('Response must be at least 10 characters.')
        if len(txt) > 500:
            raise forms.ValidationError('Response must be at most 500 characters.')
        return txt
