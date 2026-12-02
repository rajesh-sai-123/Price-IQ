from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from accounts import views as account_views

urlpatterns = [
    path('admin/', admin.site.urls), # Standard Django Admin
    
    # Authentication Routes
    path('signup/', account_views.signup_view, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='store_home'), name='logout'),
    
    # App-specific Routes
    path('', include('store.urls')),
    path('analytics/', include('products.urls')),
]