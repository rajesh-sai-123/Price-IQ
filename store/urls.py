# store/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.store_home, name='store_home'),
    path('shop/', views.shop, name='shop'),
    path('product/<str:product_id>/', views.product_detail_store, name='product_detail_store'),
    path('cart/', views.cart_view, name='cart'),
    path('add-to-cart/<str:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('update-cart/<str:product_id>/', views.update_cart, name='update_cart'),  # ← Add product_id
    path('remove-from-cart/<str:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-success/<str:order_id>/', views.order_success, name='order_success'),
]
