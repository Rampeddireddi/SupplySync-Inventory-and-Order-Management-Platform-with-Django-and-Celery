"""Purchase Order URL patterns."""
from django.urls import path
from .views import (
    PurchaseOrderListCreateView,
    PurchaseOrderDetailView,
    PurchaseOrderSubmitView,
    PurchaseOrderApproveView,
    PurchaseOrderReceiveView,
    PurchaseOrderCancelView,
)

urlpatterns = [
    path('', PurchaseOrderListCreateView.as_view(), name='purchase-order-list-create'),
    path('<int:pk>/', PurchaseOrderDetailView.as_view(), name='purchase-order-detail'),
    path('<int:pk>/submit/', PurchaseOrderSubmitView.as_view(), name='purchase-order-submit'),
    path('<int:pk>/approve/', PurchaseOrderApproveView.as_view(), name='purchase-order-approve'),
    path('<int:pk>/receive/', PurchaseOrderReceiveView.as_view(), name='purchase-order-receive'),
    path('<int:pk>/cancel/', PurchaseOrderCancelView.as_view(), name='purchase-order-cancel'),
]
