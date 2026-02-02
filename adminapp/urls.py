from django.urls import path
from . import views

urlpatterns = [
    path('users/', views.view_all_users, name='view_all_users'),
    path('', views.view_all_users, name='admin_dashboard'), # Default view
    path('add-product/', views.add_product, name='add_product'),
    path('orders/', views.view_orders, name='view_orders'),
    path('sale-report/', views.sale_report, name='sale_report'),
    path('logout/', views.admin_logout, name='admin_logout'),
]
