"""Sales Order URL patterns."""
from django.urls import path
from .views import (
    SalesOrderListCreateView,
    SalesOrderDetailView,
    SalesOrderDispatchView,
    SalesOrderDeliverView,
    SalesOrderCancelView,
)

urlpatterns = [
    path('', SalesOrderListCreateView.as_view(), name='sales-order-list-create'),
    path('<int:pk>/', SalesOrderDetailView.as_view(), name='sales-order-detail'),
    path('<int:pk>/dispatch/', SalesOrderDispatchView.as_view(), name='sales-order-dispatch'),
    path('<int:pk>/deliver/', SalesOrderDeliverView.as_view(), name='sales-order-deliver'),
    path('<int:pk>/cancel/', SalesOrderCancelView.as_view(), name='sales-order-cancel'),
]
