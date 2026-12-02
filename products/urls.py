from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('products/', views.product_list, name='product_list'),
    path('products/<str:product_id>/', views.product_detail, name='product_detail'),
    path('price-predictor/', views.price_predictor, name='price_predictor'),
    path('refresh-predictions/', views.refresh_predictions, name='refresh_predictions'),
    path('api/analytics/', views.analytics_api, name='analytics_api'),
]