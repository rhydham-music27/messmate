from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.http import JsonResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import TemplateView, FormView, DetailView, ListView
from decimal import Decimal
from django.utils import timezone
from django.utils.decorators import method_decorator

from .models import Cart, CartItem, Order, OrderItem
from payments.models import Payment, Wallet
from .forms import CheckoutForm, UpdateCartItemForm, RestaurantOrderStatusForm, DeliveryStatusForm, OrderFilterForm
from restaurants.models import MenuItem
from accounts.decorators import restaurant_owner_required, delivery_personnel_required


class CartView(LoginRequiredMixin, TemplateView):
    template_name = 'orders/cart.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        items = cart.items.select_related('menu_item', 'menu_item__restaurant')
        restaurant = cart.get_restaurant()
        subtotal = sum((i.get_subtotal() for i in items), Decimal('0.00'))
        delivery_fee = Decimal('0.00')
        tax_amount = Decimal('0.00')
        total = subtotal + delivery_fee + tax_amount
        rest_ids = set(i.menu_item.restaurant_id for i in items)
        cart_valid = (items.exists() and len(rest_ids) <= 1)
        ctx.update({
            'cart': cart,
            'items': items,
            'restaurant': restaurant,
            'subtotal': subtotal,
            'delivery_fee': delivery_fee,
            'tax_amount': tax_amount,
            'total': total,
            'cart_valid': cart_valid,
        })
        return ctx


@login_required
def AddToCartView(request, menu_item_id):
    menu_item = get_object_or_404(MenuItem, pk=menu_item_id)
    if hasattr(menu_item, 'is_available') and not menu_item.is_available:
        messages.error(request, 'This item is currently unavailable.')
        return redirect(request.META.get('HTTP_REFERER', reverse('orders:cart')))

    cart, _ = Cart.objects.get_or_create(user=request.user)
    existing_restaurant = cart.get_restaurant()
    if existing_restaurant and existing_restaurant.id != menu_item.restaurant_id:
        messages.error(request, 'Your cart can only contain items from one restaurant.')
        return redirect(reverse('orders:cart'))

    item, created = CartItem.objects.get_or_create(cart=cart, menu_item=menu_item)
    if not created:
        item.increment_quantity()
    messages.success(request, 'Item added to cart')
    return redirect(request.META.get('HTTP_REFERER', reverse('orders:cart')))


@login_required
def UpdateCartItemView(request, item_id):
    if request.method != 'POST':
        raise Http404
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    form = UpdateCartItemForm(request.POST)
    if form.is_valid():
        qty = form.cleaned_data['quantity']
        item.update_quantity(qty)
        subtotal = item.get_subtotal()
        total = cart.get_total_price()
        return JsonResponse({'ok': True, 'subtotal': f"{subtotal:.2f}", 'total': f"{total:.2f}"})
    return JsonResponse({'ok': False, 'errors': form.errors}, status=400)


@login_required
def RemoveFromCartView(request, item_id):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    item.delete()
    messages.success(request, 'Item removed from cart')
    return redirect(reverse('orders:cart'))


class CheckoutView(LoginRequiredMixin, FormView):
    form_class = CheckoutForm
    template_name = 'orders/checkout.html'

    def dispatch(self, request, *args, **kwargs):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        if cart.is_empty():
            messages.error(request, 'Your cart is empty.')
            return redirect('orders:cart')
        items = cart.items.select_related('menu_item', 'menu_item__restaurant')
        rest_ids = set(i.menu_item.restaurant_id for i in items)
        if len(rest_ids) > 1:
            messages.error(request, 'Cart can only contain items from one restaurant.')
            return redirect('orders:cart')
        unavailable = [i for i in items if hasattr(i.menu_item, 'is_available') and not i.menu_item.is_available]
        if unavailable:
            messages.warning(request, 'Some items became unavailable. Please review your cart.')
            return redirect('orders:cart')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        cart = Cart.objects.get(user=self.request.user)
        items = cart.items.select_related('menu_item', 'menu_item__restaurant')
        subtotal = sum((i.get_subtotal() for i in items), Decimal('0.00'))
        delivery_fee = Decimal('0.00')
        tax_amount = Decimal('0.00')
        total = subtotal + delivery_fee + tax_amount
        ctx.update({
            'cart': cart,
            'items': items,
            'restaurant': cart.get_restaurant(),
            'subtotal': subtotal,
            'delivery_fee': delivery_fee,
            'tax_amount': tax_amount,
            'total': total,
        })
        return ctx

    def form_valid(self, form):
        self.request.session['checkout_data'] = {
            'delivery_address': form.cleaned_data['delivery_address'],
            'phone_number': form.cleaned_data['phone_number'],
            'payment_method': form.cleaned_data['payment_method'],
            'special_instructions': form.cleaned_data.get('special_instructions', ''),
        }
        return redirect('orders:place_order')


@login_required
def PlaceOrderView(request):
    data = request.session.get('checkout_data')
    if not data:
        messages.error(request, 'Checkout data missing. Please try again.')
        return redirect('orders:checkout')

    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = list(cart.items.select_related('menu_item', 'menu_item__restaurant'))
    if not items:
        messages.error(request, 'Your cart is empty.')
        return redirect('orders:cart')
    rest_ids = {i.menu_item.restaurant_id for i in items}
    if len(rest_ids) > 1:
        messages.error(request, 'Cart can only contain items from one restaurant.')
        return redirect('orders:cart')
    if any((hasattr(i.menu_item, 'is_available') and not i.menu_item.is_available) for i in items):
        messages.error(request, 'Some items are unavailable. Please review your cart.')
        return redirect('orders:cart')

    restaurant = items[0].menu_item.restaurant

    # Calculate totals
    subtotal = sum((i.menu_item.price * i.quantity for i in items), Decimal('0.00'))
    delivery_fee = Decimal('0.00')
    tax_amount = Decimal('0.00')
    total_amount = subtotal + delivery_fee + tax_amount

    # If WALLET selected, ensure sufficient balance before creating order
    if data.get('payment_method') == Order.PaymentMethod.WALLET:
        try:
            wallet = request.user.wallet
        except Wallet.DoesNotExist:
            messages.error(request, 'Wallet not found. Please contact support.')
            return redirect('orders:checkout')
        if not wallet.has_sufficient_balance(total_amount):
            messages.error(request, 'Insufficient wallet balance. Please add funds or choose Cash on Delivery.')
            return redirect('orders:checkout')
    try:
        with transaction.atomic():
            order = Order.objects.create(
                customer=request.user,
                restaurant=restaurant,
                delivery_address=data['delivery_address'],
                payment_method=data['payment_method'],
                special_instructions=data.get('special_instructions', ''),
                delivery_fee=Decimal('0.00'),
                tax_amount=Decimal('0.00'),
                discount_amount=Decimal('0.00'),
            )

            for ci in items:
                OrderItem.objects.create(
                    order=order,
                    menu_item=ci.menu_item,
                    quantity=ci.quantity,
                    price_at_purchase=ci.menu_item.price,
                    subtotal=ci.menu_item.price * ci.quantity,
                )

            order.total_amount = order.calculate_total()
            order.save(update_fields=['total_amount'])

            # Process payment if WALLET
            if order.payment_method == Order.PaymentMethod.WALLET:
                # lock wallet row
                w = Wallet.objects.select_for_update().get(pk=wallet.pk)
                w.deduct_funds(order.total_amount)
                Payment.objects.create(
                    order=order,
                    wallet=w,
                    payment_method=Order.PaymentMethod.WALLET,
                    amount=order.total_amount,
                    status=Payment.Status.COMPLETED,
                    payment_type=Payment.PaymentType.ORDER_PAYMENT,
                    completed_at=timezone.now(),
                )

            cart.clear_cart()
        request.session.pop('checkout_data', None)
        messages.success(request, 'Order placed successfully!')
        return redirect('orders:order_confirmation', pk=order.pk)
    except Exception:
        messages.error(request, 'Failed to place the order. Please try again.')
        return redirect('orders:checkout')


class OrderConfirmationView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'orders/order_confirmation.html'

    def get_queryset(self):
        return super().get_queryset().filter(customer=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        order: Order = self.object
        items = order.items.select_related('menu_item').all()
        from decimal import Decimal
        items_total = sum((it.subtotal for it in items), Decimal('0.00'))
        ctx.update({'items': items, 'items_total': items_total})
        return ctx


class OrderHistoryView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'orders/order_history.html'
    context_object_name = 'orders'
    paginate_by = 10

    def get_queryset(self):
        return self.request.user.orders.select_related('restaurant').order_by('-placed_at')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        orders_qs = self.get_queryset()
        total_orders = orders_qs.count()
        total_spent = sum((o.total_amount for o in orders_qs), Decimal('0.00'))
        ctx.update({'total_orders': total_orders, 'total_spent': total_spent})
        return ctx


class OrderDetailView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'orders/order_detail.html'
    context_object_name = 'order'

    def get_queryset(self):
        return super().get_queryset().filter(customer=self.request.user).select_related('restaurant')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        order: Order = self.object
        ctx['items'] = order.items.select_related('menu_item')
        ctx['can_cancel'] = order.can_cancel()
        return ctx


# Phase 6: Restaurant owner dashboards and actions
@method_decorator(restaurant_owner_required, name='dispatch')
class RestaurantOrdersView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'orders/restaurant_orders.html'
    context_object_name = 'orders'
    paginate_by = 20

    def get_queryset(self):
        qs = Order.objects.filter(restaurant__owner=self.request.user).select_related('customer', 'restaurant').order_by('-placed_at')
        # Apply filters
        status = self.request.GET.get('status') or ''
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        search = self.request.GET.get('search')
        restaurant_id = self.request.GET.get('restaurant')
        if restaurant_id:
            qs = qs.filter(restaurant_id=restaurant_id)
        if status:
            qs = qs.filter(status=status)
        if date_from:
            qs = qs.filter(placed_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(placed_at__date__lte=date_to)
        if search:
            qs = qs.filter(order_number__icontains=search) | qs.filter(customer__username__icontains=search) | qs.filter(customer__email__icontains=search)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = OrderFilterForm(self.request.GET or None)
        orders_qs = self.get_queryset()
        pending_statuses = [Order.Status.PLACED, Order.Status.PREPARING]
        total_orders = orders_qs.count()
        pending_orders = orders_qs.filter(status__in=pending_statuses).count()
        completed_orders = orders_qs.filter(status=Order.Status.DELIVERED).count()
        total_revenue = sum((o.total_amount for o in orders_qs.filter(status=Order.Status.DELIVERED)), Decimal('0.00'))
        # Grouping by restaurant not rendered specifically, but pass list
        ctx.update({
            'filter_form': form,
            'total_orders': total_orders,
            'pending_orders': pending_orders,
            'completed_orders': completed_orders,
            'total_revenue': total_revenue,
            'restaurants': getattr(self.request.user, 'restaurants', None).all() if hasattr(self.request.user, 'restaurants') else [],
        })
        return ctx


@method_decorator(restaurant_owner_required, name='dispatch')
class RestaurantOrderDetailView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'orders/restaurant_order_detail.html'
    context_object_name = 'order'

    def get_queryset(self):
        return Order.objects.filter(restaurant__owner=self.request.user).select_related('customer', 'restaurant')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        order: Order = self.object
        ctx['items'] = order.items.select_related('menu_item')
        ctx['status_form'] = RestaurantOrderStatusForm()
        ctx['can_update_status'] = order.status in [Order.Status.PLACED, Order.Status.PREPARING, Order.Status.READY]
        return ctx


@login_required
@restaurant_owner_required
def UpdateRestaurantOrderStatusView(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    if order.restaurant.owner != request.user:
        raise Http404
    if request.method != 'POST':
        return redirect('orders:restaurant_order_detail', pk=order.pk)
    form = RestaurantOrderStatusForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Invalid data submitted.')
        return redirect('orders:restaurant_order_detail', pk=order.pk)
    new_status = form.cleaned_data['status']
    current = order.status
    valid = (
        (current == Order.Status.PLACED and new_status == Order.Status.PREPARING) or
        (current == Order.Status.PREPARING and new_status == Order.Status.READY) or
        (new_status == Order.Status.CANCELLED)
    )
    if not valid:
        messages.error(request, 'Invalid status transition.')
        return redirect('orders:restaurant_order_detail', pk=order.pk)
    try:
        with transaction.atomic():
            order.status = new_status
            order.save(update_fields=['status', 'updated_at'])
        messages.success(request, f"Order status updated to {new_status}.")
    except Exception:
        messages.error(request, 'Failed to update order status.')
    return redirect('orders:restaurant_order_detail', pk=order.pk)


# Phase 6: Delivery personnel dashboard and actions
@method_decorator(delivery_personnel_required, name='dispatch')
class DeliveryDashboardView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'orders/delivery_dashboard.html'
    context_object_name = 'orders'
    paginate_by = 15

    def get_queryset(self):
        qs = Order.objects.filter(delivery_personnel=self.request.user).select_related('customer', 'restaurant').order_by('-placed_at')
        status = self.request.GET.get('status') or ''
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        if status:
            if status == 'pending':
                qs = qs.filter(status=Order.Status.OUT_FOR_DELIVERY)
            elif status == 'completed':
                qs = qs.filter(status=Order.Status.DELIVERED)
        if date_from:
            qs = qs.filter(placed_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(placed_at__date__lte=date_to)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        orders_qs = self.get_queryset()
        total_deliveries = orders_qs.count()
        pending_deliveries = orders_qs.filter(status=Order.Status.OUT_FOR_DELIVERY).count()
        completed_deliveries = orders_qs.filter(status=Order.Status.DELIVERED).count()
        ctx.update({
            'total_deliveries': total_deliveries,
            'pending_deliveries': pending_deliveries,
            'completed_deliveries': completed_deliveries,
        })
        return ctx


@login_required
@delivery_personnel_required
def UpdateDeliveryStatusView(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    if order.delivery_personnel != request.user:
        raise Http404
    if request.method != 'POST':
        return redirect('orders:delivery_dashboard')
    form = DeliveryStatusForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Invalid data submitted.')
        return redirect('orders:delivery_dashboard')
    new_status = form.cleaned_data['status']
    current = order.status
    valid = (
        (current == Order.Status.READY and new_status == Order.Status.OUT_FOR_DELIVERY) or
        (current == Order.Status.OUT_FOR_DELIVERY and new_status == Order.Status.DELIVERED)
    )
    if not valid:
        messages.error(request, 'Invalid status transition.')
        return redirect('orders:delivery_dashboard')
    try:
        with transaction.atomic():
            order.status = new_status
            if new_status == Order.Status.DELIVERED:
                order.delivered_at = timezone.now()
            order.save(update_fields=['status', 'delivered_at', 'updated_at'] if new_status == Order.Status.DELIVERED else ['status', 'updated_at'])
        messages.success(request, f"Order status updated to {new_status}.")
    except Exception:
        messages.error(request, 'Failed to update order status.')
    return redirect('orders:delivery_dashboard')


# Phase 6: Student order tracking
class OrderTrackingView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'orders/order_tracking.html'
    context_object_name = 'order'

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user).select_related('restaurant', 'delivery_personnel')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        order: Order = self.object
        ctx['items'] = order.items.select_related('menu_item')
        # Simple timeline data for Phase 6
        ctx['status_timeline'] = [
            {'label': 'PLACED', 'time': order.placed_at},
            {'label': order.status, 'time': order.updated_at},
        ]
        # naive ETA: placed_at + 60 mins
        eta = (order.placed_at + timezone.timedelta(minutes=60)) if order.status not in [Order.Status.DELIVERED, Order.Status.CANCELLED] else None
        ctx['estimated_delivery_time'] = eta
        return ctx
