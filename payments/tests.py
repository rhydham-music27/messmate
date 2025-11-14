from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from orders.models import Order, Cart, CartItem
from restaurants.models import Restaurant, MenuItem
from .models import Wallet, Payment


class WalletModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password='pass123')

    def test_wallet_auto_created_signal(self):
        # Signal should create wallet on user creation
        self.assertTrue(hasattr(self.user, 'wallet'))
        self.assertEqual(self.user.wallet.get_balance(), Decimal('0.00'))

    def test_add_and_deduct_funds(self):
        w = self.user.wallet
        w.add_funds(Decimal('100.00'))
        self.assertEqual(w.get_balance(), Decimal('100.00'))
        w.deduct_funds(Decimal('40.00'))
        self.assertEqual(w.get_balance(), Decimal('60.00'))

    def test_insufficient_balance_raises(self):
        w = self.user.wallet
        with self.assertRaises(Exception):
            w.deduct_funds(Decimal('1.00'))


class PaymentModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='bob', password='pass123')
        self.wallet = self.user.wallet

    def test_generate_transaction_id_unique(self):
        t1 = Payment.generate_transaction_id()
        t2 = Payment.generate_transaction_id()
        self.assertNotEqual(t1, t2)

    def test_mark_completed_and_failed(self):
        p = Payment.objects.create(
            wallet=self.wallet,
            payment_method=Order.PaymentMethod.WALLET,
            amount=Decimal('10.00'),
            payment_type=Payment.PaymentType.WALLET_TOPUP,
        )
        p.mark_completed()
        self.assertEqual(p.status, Payment.Status.COMPLETED)
        self.assertIsNotNone(p.completed_at)
        p.mark_failed()
        self.assertEqual(p.status, Payment.Status.FAILED)


class WalletViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='carol', password='pass123')
        self.client.login(username='carol', password='pass123')

    def test_wallet_view(self):
        resp = self.client.get(reverse('payments:wallet'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('wallet', resp.context)

    def test_add_funds_flow(self):
        resp = self.client.post(reverse('payments:add_funds'), {'amount': '250.00'})
        self.assertEqual(resp.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.wallet.get_balance(), Decimal('250.00'))
        self.assertTrue(Payment.objects.filter(wallet=self.user.wallet, payment_type=Payment.PaymentType.WALLET_TOPUP).exists())


class WalletOrderIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='dave', password='pass123')
        self.client.login(username='dave', password='pass123')
        self.restaurant = Restaurant.objects.create(name='R1', address='A', owner=self.user)
        self.item = MenuItem.objects.create(restaurant=self.restaurant, name='Dish', price=Decimal('50.00'))

    def _prepare_cart(self):
        cart, _ = Cart.objects.get_or_create(user=self.user)
        CartItem.objects.create(cart=cart, menu_item=self.item, quantity=2)

    def test_place_order_with_wallet_insufficient(self):
        self._prepare_cart()
        session = self.client.session
        session['checkout_data'] = {
            'delivery_address': 'Addr', 'phone_number': '9999999999', 'payment_method': 'WALLET', 'special_instructions': ''
        }
        session.save()
        resp = self.client.get(reverse('orders:place_order'))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Order.objects.count(), 0)

    def test_place_order_with_wallet_sufficient(self):
        self.user.wallet.add_funds(Decimal('200.00'))
        self._prepare_cart()
        session = self.client.session
        session['checkout_data'] = {
            'delivery_address': 'Addr', 'phone_number': '9999999999', 'payment_method': 'WALLET', 'special_instructions': ''
        }
        session.save()
        resp = self.client.get(reverse('orders:place_order'))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)
        self.user.refresh_from_db()
        self.assertLess(self.user.wallet.get_balance(), Decimal('200.00'))
        self.assertTrue(Payment.objects.filter(payment_type=Payment.PaymentType.ORDER_PAYMENT, status=Payment.Status.COMPLETED).exists())
