from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from accounts.decorators import restaurant_owner_required
from .models import Restaurant, MenuItem
from .forms import RestaurantForm, MenuItemForm, RestaurantSearchForm


class RestaurantListView(ListView):
    model = Restaurant
    template_name = 'restaurants/restaurant_list.html'
    context_object_name = 'restaurants'
    paginate_by = 12

    def get_queryset(self):
        qs = Restaurant.objects.filter(is_active=True).order_by('-average_rating', 'name')
        self.search_form = RestaurantSearchForm(self.request.GET or None)
        if self.search_form.is_valid():
            data = self.search_form.cleaned_data
            search = data.get('search_query')
            if search:
                qs = qs.filter(Q(name__icontains=search) | Q(description__icontains=search))
            min_rating = data.get('min_rating')
            if min_rating is not None:
                qs = qs.filter(average_rating__gte=min_rating)
            if data.get('is_open_now'):
                # Evaluate open-now in Python layer
                qs = [r for r in qs if r.is_open()]
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = getattr(self, 'search_form', RestaurantSearchForm())
        return context


class RestaurantDetailView(DetailView):
    model = Restaurant
    template_name = 'restaurants/restaurant_detail.html'
    context_object_name = 'restaurant'

    def get_queryset(self):
        return Restaurant.objects.filter(is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        restaurant = self.object
        items = restaurant.menu_items.filter(is_available=True).order_by('category', 'name')
        context['menu_items'] = items
        # Group by category
        grouped = {}
        for item in items:
            grouped.setdefault(item.category, []).append(item)
        context['categories'] = grouped
        context['is_owner'] = self.request.user.is_authenticated and self.request.user == restaurant.owner
        # Reviews context additions
        context['recent_reviews'] = restaurant.reviews.select_related('customer').order_by('-created_at')[:3]
        user_can_review = False
        delivered_order_id = None
        if self.request.user.is_authenticated:
            from orders.models import Order
            qs = Order.objects.filter(customer=self.request.user, restaurant=restaurant, status=Order.Status.DELIVERED)
            user_can_review = qs.exists()
            if user_can_review:
                delivered_order_id = qs.values_list('id', flat=True).first()
        context['user_can_review'] = user_can_review
        context['delivered_order_id'] = delivered_order_id
        return context


@method_decorator(restaurant_owner_required, name='dispatch')
class OwnerDashboardView(LoginRequiredMixin, ListView):
    model = Restaurant
    template_name = 'restaurants/owner_dashboard.html'
    context_object_name = 'restaurants'

    def get_queryset(self):
        return self.request.user.restaurants.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        my_restaurants = context['restaurants']
        context['total_restaurants'] = my_restaurants.count()
        context['total_menu_items'] = MenuItem.objects.filter(restaurant__owner=self.request.user).count()
        agg = my_restaurants.aggregate(avg=Avg('average_rating'))
        context['average_rating'] = agg['avg'] or 0
        return context


@method_decorator(restaurant_owner_required, name='dispatch')
class RestaurantCreateView(LoginRequiredMixin, CreateView):
    model = Restaurant
    form_class = RestaurantForm
    template_name = 'restaurants/restaurant_form.html'
    success_url = reverse_lazy('restaurants:owner_dashboard')

    def form_valid(self, form):
        obj = form.save(commit=False)
        obj.owner = self.request.user
        obj.save()
        messages.success(self.request, 'Restaurant created successfully')
        return redirect(self.get_success_url())


@method_decorator(restaurant_owner_required, name='dispatch')
class RestaurantUpdateView(LoginRequiredMixin, UpdateView):
    model = Restaurant
    form_class = RestaurantForm
    template_name = 'restaurants/restaurant_form.html'

    def get_queryset(self):
        return self.request.user.restaurants.all()

    def get_success_url(self):
        return reverse('restaurants:restaurant_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, 'Restaurant updated successfully')
        return super().form_valid(form)


@method_decorator(restaurant_owner_required, name='dispatch')
class RestaurantDeleteView(LoginRequiredMixin, DeleteView):
    model = Restaurant
    template_name = 'restaurants/restaurant_confirm_delete.html'
    success_url = reverse_lazy('restaurants:owner_dashboard')

    def get_queryset(self):
        return self.request.user.restaurants.all()

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Restaurant deleted successfully')
        return super().delete(request, *args, **kwargs)


@method_decorator(restaurant_owner_required, name='dispatch')
class MenuManagementView(LoginRequiredMixin, ListView):
    model = MenuItem
    template_name = 'restaurants/menu_management.html'
    context_object_name = 'items'

    def dispatch(self, request, *args, **kwargs):
        self.restaurant = get_object_or_404(Restaurant, pk=kwargs.get('restaurant_pk'))
        if self.restaurant.owner != request.user:
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return MenuItem.objects.filter(restaurant=self.restaurant).order_by('category', 'name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant'] = self.restaurant
        grouped = {}
        for item in context['items']:
            grouped.setdefault(item.category, []).append(item)
        context['grouped_items'] = grouped
        return context


@method_decorator(restaurant_owner_required, name='dispatch')
class MenuItemCreateView(LoginRequiredMixin, CreateView):
    model = MenuItem
    form_class = MenuItemForm
    template_name = 'restaurants/menuitem_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.restaurant = get_object_or_404(Restaurant, pk=kwargs.get('restaurant_pk'))
        if self.restaurant.owner != request.user:
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        obj = form.save(commit=False)
        obj.restaurant = self.restaurant
        obj.save()
        messages.success(self.request, 'Menu item added successfully')
        return redirect('restaurants:menu_management', restaurant_pk=self.restaurant.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant'] = self.restaurant
        return context


@method_decorator(restaurant_owner_required, name='dispatch')
class MenuItemUpdateView(LoginRequiredMixin, UpdateView):
    model = MenuItem
    form_class = MenuItemForm
    template_name = 'restaurants/menuitem_form.html'

    def get_queryset(self):
        return MenuItem.objects.filter(restaurant__owner=self.request.user)

    def get_success_url(self):
        return reverse('restaurants:menu_management', kwargs={'restaurant_pk': self.object.restaurant.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['restaurant'] = self.object.restaurant
        messages.success(self.request, 'Menu item updated successfully')
        return context


@method_decorator(restaurant_owner_required, name='dispatch')
class MenuItemDeleteView(LoginRequiredMixin, DeleteView):
    model = MenuItem
    template_name = 'restaurants/menuitem_confirm_delete.html'

    def get_queryset(self):
        return MenuItem.objects.filter(restaurant__owner=self.request.user)

    def get_success_url(self):
        restaurant_pk = self.object.restaurant.pk
        messages.success(self.request, 'Menu item deleted successfully')
        return reverse('restaurants:menu_management', kwargs={'restaurant_pk': restaurant_pk})

