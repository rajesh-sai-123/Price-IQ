from django.core.management.base import BaseCommand
from products.models import Product
import csv
from decimal import Decimal

class Command(BaseCommand):
    help = 'Import products from CSV file'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to CSV file')

    def handle(self, *args, **kwargs):
        csv_file = kwargs['csv_file']
        
        self.stdout.write(self.style.SUCCESS(f'Importing products from {csv_file}...'))
        
        imported = 0
        updated = 0
        
        with open(csv_file, 'r') as file:
            reader = csv.DictReader(file)
            
            for row in reader:
                product_id = row['Product ID']
                
                # Check if product exists
                product, created = Product.objects.update_or_create(
                    product_id=product_id,
                    defaults={
                        'name': row['Product Name'],
                        'category': row['Category'],
                        'base_price': Decimal(row['Base Price']),
                        'units_sold': int(float(row['Units Sold'])),
                        'total_revenue': Decimal(row['Total Revenue']),
                        'competitor_price': Decimal(row['Competitor Price']),
                        'stock_level': int(float(row['Stock Level'])),
                        'current_price': Decimal(row['Current Price']),
                        'predicted_price': Decimal(row['Predicted Price']) if row.get('Predicted Price') else None,
                        'customer_reviews': int(float(row['Customer Reviews'])),
                        'average_rating': Decimal(row['Average Rating']),
                    }
                )
                
                if created:
                    imported += 1
                else:
                    updated += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully imported {imported} products and updated {updated} products'
            )
        )
