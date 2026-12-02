# store/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse  # ← IMPORTANT for AJAX
from products.models import Product
from .models import Cart, CartItem, Order, OrderItem
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def get_product_image(product):
    """Get appropriate image for product based on category"""
    category_images = {
        'Electronics': [
            'electronics-img-1.jpg',
            'electronics-img-2.jpg',
            'electronics-img-3.jpg',
            'electronics-img-4.jpg',
        ],
        'Clothing': [
            'clothing-img-1.jpg',
            'clothing-img-2.jpg',
            'clothing-img-3.jpg',
            'clothing-img-4.jpg',
        ],
        'Home': [
            'home-img-1.jpg',
            'home-img-2.jpg',
            'home-img-3.jpg',
            'home-img-4.jpg',
        ],
        'Toys': [
            'toy-img-1.jpg',
            'toy-img-2.jpg',
            'toy-img-3.jpg',
            'toy-img-4.jpg',
        ],
    }

    images = category_images.get(product.category, ['electronics-img-1.jpg'])
    index = hash(product.product_id) % len(images)
    return f'store/{images[index]}'


def get_or_create_cart(request):
    """Get or create cart for current session"""
    if not request.session.session_key:
        request.session.create()

    cart, created = Cart.objects.get_or_create(
        session_key=request.session.session_key
    )
    if created:
        logger.info(f'New cart created - Session: {request.session.session_key}')
    return cart


def store_home(request):
    """Store homepage with featured products"""
    products = Product.objects.all().order_by('-average_rating')[:8]

    for product in products:
        product.image_url = get_product_image(product)

    context = {
        'products': products,
        'cart_items': get_or_create_cart(request).get_cart_items,
    }
    return render(request, 'store/home.html', context)


def shop(request):
    """Shop page with all products and filters"""
    from django.db.models import Q

    products = Product.objects.all()

    category = request.GET.get('category')
    search = request.GET.get('search')
    sort = request.GET.get('sort', 'name')

    if category:
        products = products.filter(category=category)

    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(product_id__icontains=search)
        )

    if sort == 'price_low':
        products = products.order_by('current_price')
    elif sort == 'price_high':
        products = products.order_by('-current_price')
    elif sort == 'rating':
        products = products.order_by('-average_rating')
    else:
        products = products.order_by('name')

    for product in products:
        product.image_url = get_product_image(product)

    context = {
        'products': products,
        'categories': Product.CATEGORY_CHOICES,
        'cart_items': get_or_create_cart(request).get_cart_items,
    }
    return render(request, 'store/shop.html', context)


def product_detail_store(request, product_id):
    """Product detail page"""
    product = get_object_or_404(Product, product_id=product_id)
    product.image_url = get_product_image(product)

    similar_products = Product.objects.filter(
        category=product.category
    ).exclude(id=product.id).order_by('-average_rating')[:4]

    for p in similar_products:
        p.image_url = get_product_image(p)

    context = {
        'product': product,
        'similar_products': similar_products,
        'cart_items': get_or_create_cart(request).get_cart_items,
    }
    return render(request, 'store/product_detail.html', context)


@transaction.atomic
def add_to_cart(request, product_id):
    """Add product to cart; supports normal POST and AJAX POST."""
    product = get_object_or_404(Product, product_id=product_id)
    cart = get_or_create_cart(request)

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1},
    )

    if not created:
        if cart_item.quantity < product.stock_level:
            cart_item.quantity += 1
            cart_item.save()
        else:
            # You could return JSON error if needed
            pass

    # AJAX request → return JSON, no redirect
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'ok': True,
            'cart_count': cart.get_cart_items,
            'product': product.name,
        })

    # Normal form submit → fallback redirect
    messages.success(request, f'{product.name} added to cart.')
    return redirect(request.META.get('HTTP_REFERER', 'shop'))


def cart_view(request):
    """Display cart"""
    cart = get_or_create_cart(request)
    cart_items = CartItem.objects.filter(cart=cart).select_related('product')

    for item in cart_items:
        item.product.image_url = get_product_image(item.product)

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'cart_items_count': cart.get_cart_items,
    }
    return render(request, 'store/cart.html', context)


@transaction.atomic
def update_cart(request, product_id):
    """Update cart item quantity"""
    if request.method == 'POST':
        try:
            product = get_object_or_404(Product, product_id=product_id)
            cart = get_or_create_cart(request)
            action = request.POST.get('action', 'increase')

            try:
                cart_item = CartItem.objects.get(cart=cart, product=product)

                if action == 'increase':
                    if cart_item.quantity < product.stock_level:
                        cart_item.quantity += 1
                        cart_item.save()
                        messages.success(request, f'Updated {product.name} quantity')
                        logger.info(f'Cart item increased - {product_id}, qty={cart_item.quantity}')
                    else:
                        messages.warning(request, f'Cannot add more. Only {product.stock_level} in stock')
                        logger.warning(f'Increase failed - stock low: {product_id}')

                elif action == 'decrease':
                    if cart_item.quantity > 1:
                        cart_item.quantity -= 1
                        cart_item.save()
                        messages.success(request, f'Updated {product.name} quantity')
                        logger.info(f'Cart item decreased - {product_id}, qty={cart_item.quantity}')
                    else:
                        cart_item.delete()
                        messages.info(request, f'Removed {product.name} from cart')
                        logger.info(f'Cart item removed - {product_id}')

            except CartItem.DoesNotExist:
                messages.error(request, 'Item not found in cart')
                logger.error(f'Cart item not found for update - {product_id}')

        except Exception as e:
            messages.error(request, 'Error updating cart')
            logger.error(f'Cart update error: {str(e)}', exc_info=True)

    return redirect('cart')


@transaction.atomic
def remove_from_cart(request, product_id):
    """Remove item from cart"""
    if request.method == 'POST':
        try:
            product = get_object_or_404(Product, product_id=product_id)
            cart = get_or_create_cart(request)

            CartItem.objects.filter(cart=cart, product=product).delete()
            messages.success(request, f'Removed {product.name} from cart')
            logger.info(f'Item removed from cart - {product_id}')

        except Exception as e:
            messages.error(request, 'Error removing item')
            logger.error(f'Remove from cart error: {str(e)}', exc_info=True)

    return redirect('cart')


def checkout(request):
    """Checkout page"""
    cart = get_or_create_cart(request)
    cart_items = CartItem.objects.filter(cart=cart).select_related('product')

    if not cart_items.exists():
        messages.warning(request, 'Your cart is empty')
        return redirect('shop')

    for item in cart_items:
        item.product.image_url = get_product_image(item.product)

    if request.method == 'POST':
        try:
            insufficient_stock = []
            for item in cart_items:
                if item.quantity > item.product.stock_level:
                    insufficient_stock.append({
                        'product': item.product.name,
                        'requested': item.quantity,
                        'available': item.product.stock_level,
                    })

            if insufficient_stock:
                logger.warning(f'Checkout failed (stock): {insufficient_stock}')
                messages.error(request, 'Some items are out of stock. Please update your cart.')
                return redirect('cart')

            name = request.POST.get('name')
            email = request.POST.get('email')
            phone = request.POST.get('phone')
            address = request.POST.get('address')
            city = request.POST.get('city')
            state = request.POST.get('state')
            zipcode = request.POST.get('zipcode')

            order = Order.objects.create(
                order_id=f'ORD-{datetime.now().strftime("%Y%m%d%H%M%S")}',
                total_amount=cart.get_cart_total,
                shipping_name=name,
                shipping_email=email,
                shipping_phone=phone,
                shipping_address=address,
                shipping_city=city,
                shipping_state=state,
                shipping_zipcode=zipcode,
            )

            logger.info(f'Order {order.order_id} created - Total: {order.total_amount}')

            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.current_price,
                )

                product = item.product
                product.stock_level -= item.quantity
                product.units_sold += item.quantity
                product.total_revenue += (item.product.current_price * item.quantity)
                product.save()

                logger.info(f'Inventory updated - {product.product_id}, sold={item.quantity}')

            cart_items.delete()

            logger.info(f'Order {order.order_id} completed')
            messages.success(request, f'Order placed successfully! Order ID: {order.order_id}')
            return redirect('order_success', order_id=order.order_id)

        except Exception as e:
            messages.error(request, 'Error processing order. Please try again.')
            logger.error(f'Checkout error: {str(e)}', exc_info=True)
            return redirect('checkout')

    context = {
        'cart': cart,
        'cart_items': cart_items,
    }
    return render(request, 'store/checkout.html', context)


def order_success(request, order_id):
    """Order success page"""
    order = get_object_or_404(Order, order_id=order_id)
    order_items = OrderItem.objects.filter(order=order).select_related('product')

    for item in order_items:
        item.product.image_url = get_product_image(item.product)

    context = {
        'order': order,
        'order_items': order_items,
    }
    return render(request, 'store/order_success.html', context)
