from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import CreateView, UpdateView, DeleteView, ListView

from accounts.decorators import restaurant_owner_required
from orders.models import Order
from .models import Review
from .forms import ReviewForm, ReviewResponseForm


class SubmitReviewView(LoginRequiredMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = 'reviews/submit_review.html'

    def dispatch(self, request, *args, **kwargs):
        self.order = get_object_or_404(Order, pk=kwargs.get('order_id'))
        if self.order.customer != request.user:
            messages.error(request, 'You can only review your own orders.')
            return redirect('orders:order_detail', pk=self.order.pk)
        if self.order.status != Order.Status.DELIVERED:
            messages.error(request, 'You can only review orders that have been delivered.')
            return redirect('orders:order_detail', pk=self.order.pk)
        if hasattr(self.order, 'review'):
            messages.info(request, 'You have already reviewed this order.')
            return redirect('reviews:edit_review', pk=self.order.review.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        review = form.save(commit=False)
        review.order = self.order
        review.restaurant = self.order.restaurant
        review.customer = self.request.user
        review.full_clean()
        review.save()
        messages.success(self.request, 'Thank you for your review!')
        return redirect('orders:order_detail', pk=self.order.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['order'] = self.order
        ctx['restaurant'] = self.order.restaurant
        return ctx


class EditReviewView(LoginRequiredMixin, UpdateView):
    model = Review
    form_class = ReviewForm
    template_name = 'reviews/submit_review.html'

    def get_queryset(self):
        return Review.objects.filter(customer=self.request.user)

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self.object.can_edit():
            messages.error(request, 'You can only edit a review within 24 hours of submission.')
            return redirect('orders:order_detail', pk=self.object.order.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, 'Review updated successfully.')
        resp = super().form_valid(form)
        return redirect('orders:order_detail', pk=self.object.order.pk)


class DeleteReviewView(LoginRequiredMixin, DeleteView):
    model = Review
    template_name = 'reviews/review_confirm_delete.html'

    def get_queryset(self):
        return Review.objects.filter(customer=self.request.user)

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self.object.can_edit():
            messages.error(request, 'You can only delete a review within 24 hours of submission.')
            return redirect('orders:order_detail', pk=self.object.order.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        messages.success(self.request, 'Review deleted successfully.')
        return reverse('orders:order_detail', kwargs={'pk': self.object.order.pk})


class RestaurantReviewsView(ListView):
    model = Review
    template_name = 'reviews/review_list.html'
    context_object_name = 'reviews'
    paginate_by = 10

    def get_queryset(self):
        from restaurants.models import Restaurant
        self.restaurant = get_object_or_404(Restaurant, pk=self.kwargs.get('restaurant_id'))
        return Review.objects.filter(restaurant=self.restaurant).select_related('customer', 'order').order_by('-created_at')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['restaurant'] = self.restaurant
        return ctx


@login_required
@restaurant_owner_required
def AddOwnerResponseView(request, review_id):
    review = get_object_or_404(Review.objects.select_related('restaurant__owner'), pk=review_id)
    if review.restaurant.owner != request.user:
        messages.error(request, 'You can only respond to reviews for your own restaurant.')
        return redirect('reviews:restaurant_reviews', restaurant_id=review.restaurant.pk)

    if request.method == 'POST':
        form = ReviewResponseForm(request.POST)
        if form.is_valid():
            review.add_owner_response(form.cleaned_data['owner_response'])
            messages.success(request, 'Response added successfully.')
        else:
            messages.error(request, 'Please correct the errors in the response form.')
        return redirect('reviews:restaurant_reviews', restaurant_id=review.restaurant.pk)
    return redirect('reviews:restaurant_reviews', restaurant_id=review.restaurant.pk)

