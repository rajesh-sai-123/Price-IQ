# products/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.db.models import (
    Count, Avg, Sum, Q, F, Case, When, IntegerField, DecimalField
)
from django.contrib import messages
from django.core.cache import cache
from django.db import transaction
from django.contrib.admin.views.decorators import staff_member_required  # ← NEW SECURITY IMPORT

from .models import Product

from decimal import Decimal, InvalidOperation
import logging

logger = logging.getLogger(__name__)

# Try to load ML models
try:
    import pickle
    import pandas as pd

    with open('rf_model.pkl', 'rb') as f:
        rf_model = pickle.load(f)
    with open('scaler.pkl', 'rb') as f:
        scaler = pickle.load(f)

    ML_MODELS_LOADED = True
    print("✓ ML models loaded successfully")
except Exception as e:
    print(f"⚠ ML models not loaded: {e}")
    rf_model = None
    scaler = None
    ML_MODELS_LOADED = False


@staff_member_required(login_url='login')
def dashboard(request):
    """
    Optimized dashboard with caching and efficient database queries.
    Restricted to Staff/Admin users only.
    """
    # Try to get cached data first
    cache_key = 'dashboard_stats_v2'
    cached_data = cache.get(cache_key)

    if cached_data:
        logger.info("Dashboard loaded from cache")
        return render(request, 'products/dashboard.html', cached_data)

    logger.info("Dashboard cache miss - calculating fresh data")

    products = Product.objects.all()

    total_products = products.count()

    aggregate_stats = products.aggregate(
        total_revenue=Sum('total_revenue'),
        avg_rating=Avg('average_rating'),
    )

    total_revenue = aggregate_stats['total_revenue'] or 0
    avg_rating = aggregate_stats['avg_rating'] or 0

    category_stats = products.values('category').annotate(
        count=Count('id'),
        avg_price=Avg('current_price'),
        total_rev=Sum('total_revenue')
    ).order_by('-total_rev')

    pricing_analysis = products.exclude(predicted_price__isnull=True).aggregate(
        overpriced=Count(Case(
            When(current_price__gt=F('predicted_price') * Decimal('1.05'), then=1),
            output_field=IntegerField(),
        )),
        underpriced=Count(Case(
            When(current_price__lt=F('predicted_price') * Decimal('0.95'), then=1),
            output_field=IntegerField(),
        )),
        optimal=Count(Case(
            When(
                current_price__gte=F('predicted_price') * Decimal('0.95'),
                current_price__lte=F('predicted_price') * Decimal('1.05'),
                then=1
            ),
            output_field=IntegerField(),
        )),
        total_with_predictions=Count('id')
    )

    overpriced = pricing_analysis['overpriced'] or 0
    underpriced = pricing_analysis['underpriced'] or 0
    optimal = pricing_analysis['optimal'] or 0
    total_with_predictions = pricing_analysis['total_with_predictions'] or 0

    ml_status = total_with_predictions > 0 and ML_MODELS_LOADED

    top_products = products.order_by('-total_revenue')[:5]
    recent_products = products.order_by('-created_at')[:8] if hasattr(Product, 'created_at') else products[:8]

    revenue_opportunity = 0
    if underpriced > 0:
        underpriced_products = products.filter(
            predicted_price__isnull=False,
            current_price__lt=F('predicted_price') * Decimal('0.95')
        ).aggregate(
            opportunity=Sum(
                (F('predicted_price') - F('current_price')) * F('units_sold')
            )
        )
        revenue_opportunity = underpriced_products['opportunity'] or 0

    context = {
        'total_products': total_products,
        'total_revenue': float(total_revenue),
        'avg_rating': round(avg_rating, 1),
        'category_stats': list(category_stats),
        'overpriced': overpriced,
        'underpriced': underpriced,
        'optimal': optimal,
        'total_with_predictions': total_with_predictions,
        'top_products': top_products,
        'recent_products': recent_products,
        'ml_enabled': ml_status,
        'revenue_opportunity': float(revenue_opportunity),
    }

    cache.set(cache_key, context, 300)
    logger.info(f"Dashboard stats cached - Products: {total_products}, ML Status: {ml_status}")

    return render(request, 'products/dashboard.html', context)


@staff_member_required(login_url='login')
def product_list(request):
    """List all products with filtering - Optimized (Admin View)"""
    products = Product.objects.all()

    category = request.GET.get('category')
    pricing_status = request.GET.get('pricing')
    search = request.GET.get('search')

    if category:
        products = products.filter(category=category)

    if search:
        products = products.filter(
            Q(name__icontains=search) | Q(product_id__icontains=search)
        )

    if pricing_status == 'overpriced':
        products = products.filter(
            predicted_price__isnull=False,
            current_price__gt=F('predicted_price')
        )
    elif pricing_status == 'underpriced':
        products = products.filter(
            predicted_price__isnull=False,
            current_price__lt=F('predicted_price')
        )
    elif pricing_status == 'optimal':
        products = products.filter(
            predicted_price__isnull=False,
            current_price__gte=F('predicted_price') * Decimal('0.95'),
            current_price__lte=F('predicted_price') * Decimal('1.05'),
        )

    context = {
        'products': products,
        'categories': Product.CATEGORY_CHOICES,
    }
    return render(request, 'products/product_list.html', context)


@staff_member_required(login_url='login')
def product_detail(request, product_id):
    """Admin/product analytics detail page"""
    product = get_object_or_404(Product, product_id=product_id)

    similar_products = Product.objects.filter(
        category=product.category
    ).exclude(id=product.id)[:6]

    context = {
        'product': product,
        'similar_products': similar_products,
    }
    return render(request, 'products/product_detail.html', context)


@staff_member_required(login_url='login')
def price_predictor(request):
    """
    Price predictor tool with strong input validation and ML integration.
    Restricted to Staff/Admin users only.
    """
    prediction_result = None

    if request.method == 'POST':
        try:
            # Parse and validate inputs
            base_price = Decimal(request.POST.get('base_price', '0'))
            competitor_price = Decimal(request.POST.get('competitor_price', '0'))
            stock_level = int(request.POST.get('stock_level', '0'))
            customer_reviews = int(request.POST.get('customer_reviews', '0'))
            average_rating = Decimal(request.POST.get('average_rating', '0'))
            category = request.POST.get('category', '')

            # Validation rules
            if not (Decimal('0.01') <= base_price <= Decimal('100000')):
                messages.error(request, 'Base price must be between 0.01 and 100000')
                raise ValueError('Invalid base price')

            if not (Decimal('0.01') <= competitor_price <= Decimal('100000')):
                messages.error(request, 'Competitor price must be between 0.01 and 100000')
                raise ValueError('Invalid competitor price')

            if not (0 <= stock_level <= 1000000):
                messages.error(request, 'Stock level must be between 0 and 1,000,000')
                raise ValueError('Invalid stock level')

            if not (0 <= customer_reviews <= 100000):
                messages.error(request, 'Customer reviews must be between 0 and 100,000')
                raise ValueError('Invalid customer reviews')

            if not (Decimal('1.0') <= average_rating <= Decimal('5.0')):
                messages.error(request, 'Average rating must be between 1.0 and 5.0')
                raise ValueError('Invalid average rating')

            category_keys = dict(Product.CATEGORY_CHOICES).keys()
            if category not in category_keys:
                messages.error(request, 'Invalid category selected')
                raise ValueError('Invalid category')

            # Prepare features DataFrame
            import pandas as pd

            features = pd.DataFrame([{
                'Base Price': float(base_price),
                'Competitor Price': float(competitor_price),
                'Stock Level': stock_level,
                'Customer Reviews': customer_reviews,
                'Average Rating': float(average_rating),
            }])

            for cat in ['Clothing', 'Electronics', 'Home', 'Toys']:
                features[f'Category_{cat}'] = 1 if category == cat else 0

            # Predict
            if ML_MODELS_LOADED and rf_model is not None and scaler is not None:
                features_scaled = scaler.transform(features)
                predicted_price = rf_model.predict(features_scaled)[0]
                logger.info(
                    f"ML prediction - base: {base_price}, competitor: {competitor_price}, "
                    f"predicted: {predicted_price}"
                )
            else:
                predicted_price = (
                    float(base_price) * 0.3
                    + float(competitor_price) * 0.7
                ) * (0.9 + float(average_rating) / 5.0 * 0.2)
                logger.warning("ML models not loaded - using fallback formula")

            price_diff = predicted_price - float(base_price)
            percent_diff = (
                (price_diff / float(base_price)) * 100 if base_price > 0 else 0
            )

            if abs(percent_diff) < 5:
                status = 'OPTIMAL'
                status_class = 'optimal'
                recommendation = (
                    'Current pricing is optimal. Maintain this price point for best results.'
                )
            elif price_diff > 0:
                status = 'UNDERPRICED'
                status_class = 'underpriced'
                recommendation = (
                    f'Consider increasing price by ${abs(price_diff):.2f} '
                    f'({abs(percent_diff):.1f}%) to maximize revenue potential.'
                )
            else:
                status = 'OVERPRICED'
                status_class = 'overpriced'
                recommendation = (
                    f'Consider decreasing price by ${abs(price_diff):.2f} '
                    f'({abs(percent_diff):.1f}%) to improve competitiveness and sales volume.'
                )

            prediction_result = {
                'predicted_price': round(predicted_price, 2),
                'base_price': float(base_price),
                'competitor_price': float(competitor_price),
                'price_difference': round(price_diff, 2),
                'percent_difference': round(percent_diff, 2),
                'status': status,
                'status_class': status_class,
                'recommendation': recommendation,
                'category': category,
                'stock_level': stock_level,
                'customer_reviews': customer_reviews,
                'average_rating': float(average_rating),
            }

            logger.info(
                f"Prediction completed - Status: {status}, "
                f"Difference: {price_diff:.2f}"
            )

        except (ValueError, InvalidOperation) as e:
            logger.error(f"Invalid input in price predictor: {str(e)}")
            messages.error(request, f'Invalid input: {str(e)}')
        except Exception as e:
            logger.error(f"Price predictor error: {str(e)}", exc_info=True)
            messages.error(request, f'Error making prediction: {str(e)}')

    context = {
        'prediction': prediction_result,
        'categories': Product.CATEGORY_CHOICES,
        'ml_enabled': ML_MODELS_LOADED,
    }
    return render(request, 'products/price_predictor.html', context)


@staff_member_required(login_url='login')
def refresh_predictions(request):
    """Refresh ML predictions and invalidate cache (Admin only)"""
    products_with_predictions = Product.objects.exclude(predicted_price__isnull=True).count()
    total_products = Product.objects.count()

    cache.delete('dashboard_stats_v2')
    logger.info("Dashboard cache invalidated")

    if products_with_predictions == total_products:
        messages.success(
            request,
            f'All {total_products} products have ML predictions from the training data'
        )
    else:
        messages.info(
            request,
            f'{products_with_predictions} of {total_products} products have predictions'
        )
    return redirect('dashboard')


@staff_member_required(login_url='login')
def analytics_api(request):
    """API endpoint for analytics data (Admin only)"""
    cache_key = 'analytics_api_data'
    cached_data = cache.get(cache_key)

    if cached_data:
        return JsonResponse(cached_data)

    products = Product.objects.all()

    price_ranges = {
        '0-50': products.filter(current_price__lt=50).count(),
        '50-100': products.filter(current_price__gte=50, current_price__lt=100).count(),
        '100-200': products.filter(current_price__gte=100, current_price__lt=200).count(),
        '200-300': products.filter(current_price__gte=200, current_price__lt=300).count(),
        '300+': products.filter(current_price__gte=300).count(),
    }

    category_revenue = list(
        products.values('category').annotate(
            revenue=Sum('total_revenue'),
            count=Count('id')
        )
    )

    rating_dist = {
        '1-2': products.filter(average_rating__lt=2).count(),
        '2-3': products.filter(average_rating__gte=2, average_rating__lt=3).count(),
        '3-4': products.filter(average_rating__gte=3, average_rating__lt=4).count(),
        '4-5': products.filter(average_rating__gte=4).count(),
    }

    data = {
        'price_ranges': price_ranges,
        'category_revenue': category_revenue,
        'rating_distribution': rating_dist,
    }

    cache.set(cache_key, data, 600)
    return JsonResponse(data)


from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


@receiver([post_save, post_delete], sender=Product)
def invalidate_caches(sender, **kwargs):
    """Clear all caches when products are modified"""
    cache.delete('dashboard_stats_v2')
    cache.delete('analytics_api_data')
    logger.info("Product caches invalidated due to product modification")