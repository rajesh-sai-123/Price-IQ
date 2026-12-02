from django.contrib import admin
from .models import Product

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['product_id', 'name', 'category', 'current_price', 'predicted_price', 
                    'stock_level', 'average_rating', 'units_sold']
    list_filter = ['category', 'created_at']
    search_fields = ['product_id', 'name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('product_id', 'name', 'category')
        }),
        ('Pricing', {
            'fields': ('base_price', 'current_price', 'predicted_price', 'competitor_price')
        }),
        ('Inventory & Sales', {
            'fields': ('stock_level', 'units_sold', 'total_revenue')
        }),
        ('Customer Feedback', {
            'fields': ('customer_reviews', 'average_rating')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )