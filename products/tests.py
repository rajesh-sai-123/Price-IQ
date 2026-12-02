# products/tests.py

from django.test import TestCase, Client
from django.urls import reverse
from decimal import Decimal

from .models import Product


class PricePredictorTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.product = Product.objects.create(
            product_id='TEST001',
            name='Test Product',
            category='Electronics',
            base_price=Decimal('100.00'),
            current_price=Decimal('120.00'),
            competitor_price=Decimal('110.00'),
            stock_level=50,
            customer_reviews=100,
            average_rating=Decimal('4.5'),
            units_sold=10,
            total_revenue=Decimal('1200.00'),
        )

    def test_price_predictor_get(self):
        """GET request should render page without prediction"""
        response = self.client.get(reverse('price_predictor'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('categories', response.context)
        self.assertIsNone(response.context['prediction'])

    def test_price_predictor_valid_input(self):
        """Valid input should return prediction in context"""
        response = self.client.post(reverse('price_predictor'), {
            'base_price': '100.00',
            'competitor_price': '95.00',
            'category': 'Electronics',
            'stock_level': '100',
            'customer_reviews': '50',
            'average_rating': '4.0',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('prediction', response.context)
        prediction = response.context['prediction']
        self.assertIsNotNone(prediction)
        self.assertIn('predicted_price', prediction)
        self.assertIn('status', prediction)

    def test_price_predictor_negative_price_rejected(self):
        """Negative base price should be rejected and no prediction returned"""
        response = self.client.post(reverse('price_predictor'), {
            'base_price': '-10.00',
            'competitor_price': '95.00',
            'category': 'Electronics',
            'stock_level': '100',
            'customer_reviews': '50',
            'average_rating': '4.0',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['prediction'])
        messages = list(response.context['messages'])
        self.assertTrue(any('base price' in str(m).lower() for m in messages))

    def test_price_predictor_invalid_rating_rejected(self):
        """Rating out of range should be rejected"""
        response = self.client.post(reverse('price_predictor'), {
            'base_price': '100.00',
            'competitor_price': '95.00',
            'category': 'Electronics',
            'stock_level': '100',
            'customer_reviews': '50',
            'average_rating': '6.0',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['prediction'])
        messages = list(response.context['messages'])
        self.assertTrue(any('rating' in str(m).lower() for m in messages))

    def test_price_predictor_invalid_category_rejected(self):
        """Unknown category should be rejected"""
        response = self.client.post(reverse('price_predictor'), {
            'base_price': '100.00',
            'competitor_price': '95.00',
            'category': 'InvalidCat',
            'stock_level': '100',
            'customer_reviews': '50',
            'average_rating': '4.0',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['prediction'])
        messages = list(response.context['messages'])
        self.assertTrue(any('category' in str(m).lower() for m in messages))


class ProductModelTests(TestCase):
    def test_price_difference_and_flags(self):
        """Test price_difference, is_overpriced, is_underpriced"""
        p = Product.objects.create(
            product_id='TEST002',
            name='Test Product 2',
            category='Home',
            base_price=Decimal('80.00'),
            current_price=Decimal('100.00'),
            competitor_price=Decimal('90.00'),
            stock_level=10,
            customer_reviews=10,
            average_rating=Decimal('3.5'),
            predicted_price=Decimal('90.00'),
        )

        self.assertEqual(p.price_difference, 10.0)
        self.assertTrue(p.is_overpriced)
        self.assertFalse(p.is_underpriced)

        p.current_price = Decimal('80.00')
        p.save()
        self.assertFalse(p.is_overpriced)
        self.assertTrue(p.is_underpriced)
