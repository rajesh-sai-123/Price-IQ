# store/tests.py

from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse

from products.models import Product
from .models import Cart, CartItem, Order


class CartTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.product = Product.objects.create(
            product_id='CART001',
            name='Cart Test Product',
            category='Electronics',
            base_price=Decimal('40.00'),
            current_price=Decimal('50.00'),
            competitor_price=Decimal('48.00'),
            stock_level=100,
            customer_reviews=10,
            average_rating=Decimal('4.0'),
        )

    def _get_cart(self):
        session = self.client.session
        return Cart.objects.get(session_key=session.session_key)

    def test_add_to_cart_creates_item(self):
        """First add_to_cart should create cart and cart item"""
        response = self.client.get(reverse('add_to_cart', args=[self.product.product_id]))
        self.assertEqual(response.status_code, 302)

        cart = self._get_cart()
        items = CartItem.objects.filter(cart=cart, product=self.product)
        self.assertEqual(items.count(), 1)
        self.assertEqual(items.first().quantity, 1)

    def test_add_to_cart_increments_quantity(self):
        """Second add_to_cart should increment quantity not create new row"""
        self.client.get(reverse('add_to_cart', args=[self.product.product_id]))
        self.client.get(reverse('add_to_cart', args=[self.product.product_id]))

        cart = self._get_cart()
        items = CartItem.objects.filter(cart=cart, product=self.product)
        self.assertEqual(items.count(), 1)
        self.assertEqual(items.first().quantity, 2)

    def test_cart_total_calculation(self):
        """Cart get_cart_total should reflect correct price*qty"""
        self.client.get(reverse('add_to_cart', args=[self.product.product_id]))
        self.client.get(reverse('add_to_cart', args=[self.product.product_id]))

        cart = self._get_cart()
        expected = self.product.current_price * 2
        self.assertEqual(cart.get_cart_total, expected)


class CheckoutTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.product = Product.objects.create(
            product_id='CHECK001',
            name='Checkout Product',
            category='Clothing',
            base_price=Decimal('60.00'),
            current_price=Decimal('75.00'),
            competitor_price=Decimal('70.00'),
            stock_level=10,
            customer_reviews=20,
            average_rating=Decimal('4.2'),
        )
        # Add one item to cart
        self.client.get(reverse('add_to_cart', args=[self.product.product_id]))

    def _get_cart(self):
        session = self.client.session
        return Cart.objects.get(session_key=session.session_key)

    def test_checkout_page_get(self):
        """GET checkout should render page"""
        response = self.client.get(reverse('checkout'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('cart_items', response.context)

    def test_successful_checkout_creates_order_and_deducts_stock(self):
        """POST checkout should create order, deduct stock, and clear cart"""
        cart = self._get_cart()
        initial_stock = self.product.stock_level
        initial_total = cart.get_cart_total  # capture before checkout

        response = self.client.post(reverse('checkout'), {
            'name': 'Test User',
            'email': 'test@example.com',
            'phone': '1234567890',
            'address': '123 Test St',
            'city': 'Test City',
            'state': 'TS',
            'zipcode': '12345',
        })

        # Should redirect to success page
        self.assertEqual(response.status_code, 302)

        # Verify order was created
        orders = Order.objects.filter(shipping_email='test@example.com')
        self.assertEqual(orders.count(), 1)
        order = orders.first()

        # Total amount should match cart total before checkout
        self.assertEqual(order.total_amount, initial_total)

        # Inventory updated
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_level, initial_stock - 1)

        # Cart cleared
        cart.refresh_from_db()
        self.assertEqual(cart.cartitem_set.count(), 0)

    def test_checkout_insufficient_stock(self):
        """Checkout should fail when quantity > stock"""
        cart = self._get_cart()
        item = cart.cartitem_set.first()
        item.quantity = 20  # more than stock_level (10)
        item.save()

        response = self.client.post(reverse('checkout'), {
            'name': 'Test User',
            'email': 'lowstock@example.com',
            'phone': '1234567890',
            'address': '123 Test St',
            'city': 'Test City',
            'state': 'TS',
            'zipcode': '12345',
        })

        # Should redirect back to cart
        self.assertEqual(response.status_code, 302)

        # No order created
        self.assertFalse(Order.objects.filter(shipping_email='lowstock@example.com').exists())

        # Stock unchanged
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_level, 10)
