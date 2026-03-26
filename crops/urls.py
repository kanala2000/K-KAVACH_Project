from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('add-to-cart/<int:crop_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.view_cart, name='view_cart'),
    path('increase/<int:crop_id>/', views.increase_quantity, name='increase_quantity'),
    path('decrease/<int:crop_id>/', views.decrease_quantity, name='decrease_quantity'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('checkout/', views.checkout, name='checkout'),
    path('add-to-cart-ajax/<int:crop_id>/<int:quantity>/', views.add_to_cart_ajax, name='add_to_cart_ajax'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('payment-success/', views.payment_success, name='payment_success'),
    path('download-invoice/<int:order_id>/', views.download_invoice, name='download_invoice'),
    path('profile/', views.profile_view, name='profile'),
]