"""Reports URL patterns."""
from django.urls import path
from .views import (
    DashboardReportView,
    InventoryValuationReportView,
    PurchaseOrderSummaryReportView,
    SalesOrderSummaryReportView,
)

urlpatterns = [
    path('dashboard/', DashboardReportView.as_view(), name='report-dashboard'),
    path('inventory-valuation/', InventoryValuationReportView.as_view(), name='report-inventory-valuation'),
    path('purchase-orders/', PurchaseOrderSummaryReportView.as_view(), name='report-purchase-orders'),
    path('sales-orders/', SalesOrderSummaryReportView.as_view(), name='report-sales-orders'),
]
