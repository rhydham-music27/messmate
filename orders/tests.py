from django.test import TestCase, Client
from django.urls import reverse
from decimal import Decimal

from accounts.models import User
from restaurants.models import Restaurant, MenuItem
from .models import Cart, CartItem, Order, OrderItem


class BaseOrderTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(username='stud', password='pass12345')
        # Minimal restaurant and menu items
        self.rest = Restaurant.objects.create(
            owner=self.student,  # owner not used for permissions in tests here
            name='Test R', address='Addr', phone_number='9999999999', email='t@r.com',
            opening_time='09:00', closing_time='21:00'
        )
        self.item1 = MenuItem.objects.create(restaurant=self.rest, name='Pizza', price=Decimal('120.00'), is_available=True)
        self.item2 = MenuItem.objects.create(restaurant=self.rest, name='Pasta', price=Decimal('80.00'), is_available=True)


class CartModelTests(BaseOrderTestCase):
    def test_cart_unique_per_user(self):
        Cart.objects.get_or_create(user=self.student)
        self.assertEqual(Cart.objects.filter(user=self.student).count(), 1)

    def test_cart_totals_and_counts(self):
        cart, _ = Cart.objects.get_or_create(user=self.student)
        CartItem.objects.create(cart=cart, menu_item=self.item1, quantity=2)
        CartItem.objects.create(cart=cart, menu_item=self.item2, quantity=1)
        self.assertEqual(cart.get_item_count(), 3)
        self.assertEqual(cart.get_total_price(), Decimal('320.00'))
        self.assertEqual(cart.get_restaurant(), self.rest)
        cart.clear_cart()
        self.assertTrue(cart.is_empty())


class OrderModelTests(BaseOrderTestCase):
    def test_order_creation_and_totals(self):
        order = Order.objects.create(customer=self.student, restaurant=self.rest, delivery_address='X', payment_method=Order.PaymentMethod.CASH)
        OrderItem.objects.create(order=order, menu_item=self.item1, quantity=2, price_at_purchase=self.item1.price, subtotal=self.item1.price*2)
        OrderItem.objects.create(order=order, menu_item=self.item2, quantity=1, price_at_purchase=self.item2.price, subtotal=self.item2.price)
        total = order.calculate_total()
        self.assertEqual(total, Decimal('320.00'))
        self.assertTrue(order.order_number.startswith('ORD-'))


class CartViewsTests(BaseOrderTestCase):
    def test_cart_requires_login(self):
        resp = self.client.get(reverse('orders:cart'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login', resp['Location'])

    def test_add_to_cart_and_update(self):
        self.client.login(username='stud', password='pass12345')
        resp = self.client.post(reverse('orders:add_to_cart', args=[self.item1.id]))
        self.assertEqual(resp.status_code, 302)
        cart = Cart.objects.get(user=self.student)
        ci = CartItem.objects.get(cart=cart, menu_item=self.item1)
        self.assertEqual(ci.quantity, 1)
        # update quantity
        upd = self.client.post(reverse('orders:update_cart_item', args=[ci.id]), {'quantity': 3})
        self.assertEqual(upd.status_code, 200)
        ci.refresh_from_db()
        self.assertEqual(ci.quantity, 3)
        # remove
        rem = self.client.get(reverse('orders:remove_from_cart', args=[ci.id]))
        self.assertEqual(rem.status_code, 302)
        self.assertFalse(CartItem.objects.filter(pk=ci.id).exists())


class CheckoutFlowTests(BaseOrderTestCase):
    def test_checkout_and_place_order(self):
        self.client.login(username='stud', password='pass12345')
        cart, _ = Cart.objects.get_or_create(user=self.student)
        CartItem.objects.create(cart=cart, menu_item=self.item1, quantity=2)
        # checkout page
        resp = self.client.get(reverse('orders:checkout'))
        self.assertEqual(resp.status_code, 200)
        # submit form stores session and redirects to place order
        post = self.client.post(reverse('orders:checkout'), {
            'delivery_address': 'Addr',
            'phone_number': '9999999999',
            'payment_method': Order.PaymentMethod.CASH,
            'special_instructions': ''
        })
        self.assertEqual(post.status_code, 302)
        self.assertIn(reverse('orders:place_order'), post['Location'])
        # place order
        placed = self.client.get(reverse('orders:place_order'))
        self.assertEqual(placed.status_code, 302)
        order = Order.objects.filter(customer=self.student).latest('placed_at')
        self.assertEqual(order.status, Order.Status.PLACED)
        self.assertEqual(order.total_amount, Decimal('240.00'))
        # cart cleared
        cart.refresh_from_db()
        self.assertTrue(cart.is_empty())
        # confirmation page
        conf = self.client.get(reverse('orders:order_confirmation', args=[order.pk]))
        self.assertEqual(conf.status_code, 200)

    def test_order_history_and_detail(self):
        self.client.login(username='stud', password='pass12345')
        order = Order.objects.create(customer=self.student, restaurant=self.rest, delivery_address='x', payment_method=Order.PaymentMethod.CASH)
        OrderItem.objects.create(order=order, menu_item=self.item1, quantity=1, price_at_purchase=self.item1.price, subtotal=self.item1.price)
        hist = self.client.get(reverse('orders:order_history'))
        self.assertContains(hist, order.order_number)
        det = self.client.get(reverse('orders:order_detail', args=[order.pk]))
        self.assertContains(det, self.item1.name)


class OrderStatusFormsTests(TestCase):
    def test_restaurant_order_status_form_valid_choices(self):
        from .forms import RestaurantOrderStatusForm
        from .models import Order
        for s in [Order.Status.PREPARING, Order.Status.READY, Order.Status.CANCELLED]:
            form = RestaurantOrderStatusForm({'status': s, 'notes': 'ok'})
            self.assertTrue(form.is_valid(), f"Should accept {s}")

    def test_restaurant_order_status_form_rejects_delivery_statuses(self):
        from .forms import RestaurantOrderStatusForm
        from .models import Order
        for s in [Order.Status.OUT_FOR_DELIVERY, Order.Status.DELIVERED]:
            form = RestaurantOrderStatusForm({'status': s})
            self.assertFalse(form.is_valid(), f"Should reject {s}")

    def test_delivery_status_form_valid_choices(self):
        from .forms import DeliveryStatusForm
        from .models import Order
        for s in [Order.Status.OUT_FOR_DELIVERY, Order.Status.DELIVERED]:
            form = DeliveryStatusForm({'status': s})
            self.assertTrue(form.is_valid(), f"Should accept {s}")

    def test_delivery_status_form_rejects_kitchen_statuses(self):
        from .forms import DeliveryStatusForm
        from .models import Order
        for s in [Order.Status.PREPARING, Order.Status.READY, Order.Status.PLACED, Order.Status.CANCELLED]:
            form = DeliveryStatusForm({'status': s})
            self.assertFalse(form.is_valid(), f"Should reject {s}")

    def test_order_filter_form_date_validation(self):
        from .forms import OrderFilterForm
        form = OrderFilterForm({'date_from': '2025-01-10', 'date_to': '2025-01-05'})
        self.assertFalse(form.is_valid())


class OrderRoleViewsTests(TestCase):
    def setUp(self):
        from accounts.models import User
        from restaurants.models import Restaurant, MenuItem
        from decimal import Decimal
        self.client = Client()
        self.owner = User.objects.create_user(username='owner', password='pass12345', is_restaurant_owner=True)
        self.delivery = User.objects.create_user(username='deli', password='pass12345', is_delivery_personnel=True)
        self.student = User.objects.create_user(username='stud2', password='pass12345')
        self.rest = Restaurant.objects.create(owner=self.owner, name='R', address='A', phone_number='9', email='r@r.com', opening_time='09:00', closing_time='21:00')
        self.item = MenuItem.objects.create(restaurant=self.rest, name='Burger', price=Decimal('50.00'), is_available=True)

    def _make_order(self, status):
        from .models import Order, OrderItem
        o = Order.objects.create(customer=self.student, restaurant=self.rest, delivery_address='addr', payment_method=Order.PaymentMethod.CASH, status=status)
        OrderItem.objects.create(order=o, menu_item=self.item, quantity=1, price_at_purchase=self.item.price, subtotal=self.item.price)
        return o

    def test_restaurant_orders_view_requires_owner(self):
        resp = self.client.get(reverse('orders:restaurant_orders'))
        self.assertEqual(resp.status_code, 302)
        self.client.login(username='owner', password='pass12345')
        ok = self.client.get(reverse('orders:restaurant_orders'))
        self.assertEqual(ok.status_code, 200)

    def test_update_restaurant_status_transition(self):
        from .models import Order
        o = self._make_order(Order.Status.PLACED)
        self.client.login(username='owner', password='pass12345')
        url = reverse('orders:update_restaurant_order_status', args=[o.id])
        resp = self.client.post(url, {'status': Order.Status.PREPARING})
        self.assertEqual(resp.status_code, 302)
        o.refresh_from_db()
        self.assertEqual(o.status, Order.Status.PREPARING)

    def test_delivery_dashboard_requires_delivery_personnel(self):
        resp = self.client.get(reverse('orders:delivery_dashboard'))
        self.assertEqual(resp.status_code, 302)
        self.client.login(username='deli', password='pass12345')
        ok = self.client.get(reverse('orders:delivery_dashboard'))
        self.assertEqual(ok.status_code, 200)

    def test_update_delivery_status_transition(self):
        from .models import Order
        o = self._make_order(Order.Status.READY)
        o.delivery_personnel = self.delivery
        o.save(update_fields=['delivery_personnel'])
        self.client.login(username='deli', password='pass12345')
        url = reverse('orders:update_delivery_status', args=[o.id])
        resp = self.client.post(url, {'status': Order.Status.OUT_FOR_DELIVERY})
        self.assertEqual(resp.status_code, 302)
        o.refresh_from_db()
        self.assertEqual(o.status, Order.Status.OUT_FOR_DELIVERY)

    def test_order_tracking_only_for_customer(self):
        from .models import Order
        o = self._make_order(Order.Status.PLACED)
        self.client.login(username='stud2', password='pass12345')
        resp = self.client.get(reverse('orders:order_tracking', args=[o.id]))
        self.assertEqual(resp.status_code, 200)
