from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Electronics', 'Electronics'),
        ('Clothing', 'Clothing'),
        ('Home', 'Home'),
        ('Toys', 'Toys'),
    ]
    
    product_id = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    units_sold = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    competitor_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    stock_level = models.IntegerField(validators=[MinValueValidator(0)])
    current_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    predicted_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    customer_reviews = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    average_rating = models.DecimalField(
        max_digits=3, 
        decimal_places=1, 
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        default=0
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.product_id} - {self.name}"
    
    @property
    def price_difference(self):
        """Calculate difference between current and predicted price"""
        if self.predicted_price:
            return float(self.current_price - self.predicted_price)
        return 0
    
    @property
    def price_optimization_percentage(self):
        """Calculate price optimization percentage"""
        if self.predicted_price and self.current_price > 0:
            return round(((self.predicted_price - self.current_price) / self.current_price) * 100, 2)
        return 0
    
    @property
    def is_overpriced(self):
        """Check if product is overpriced compared to ML prediction"""
        if self.predicted_price:
            return self.current_price > self.predicted_price
        return False
    
    @property
    def is_underpriced(self):
        """Check if product is underpriced compared to ML prediction"""
        if self.predicted_price:
            return self.current_price < self.predicted_price
        return False
