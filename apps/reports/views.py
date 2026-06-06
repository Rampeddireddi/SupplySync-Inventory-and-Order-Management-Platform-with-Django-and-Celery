"""Reports views."""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsAdminUser, IsWarehouseManagerOrAdmin, IsProcurementManagerOrAdmin
from . import services


class DashboardReportView(APIView):
    """GET /api/v1/reports/dashboard/ - Aggregated dashboard metrics."""

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated
        from apps.accounts.models import UserRole

        class IsReportsAllowed(IsAuthenticated):
            def has_permission(self, request, view):
                if not super().has_permission(request, view):
                    return False
                return request.user.role in [
                    UserRole.ADMIN,
                    UserRole.WAREHOUSE_MANAGER,
                    UserRole.PROCUREMENT_MANAGER,
                ]

        return [IsReportsAllowed()]

    def get(self, request):
        summary = services.get_dashboard_summary()
        return Response(summary)


class InventoryValuationReportView(APIView):
    """GET /api/v1/reports/inventory-valuation/ - Inventory value by warehouse."""

    def get_permissions(self):
        return [IsWarehouseManagerOrAdmin()]

    def get(self, request):
        warehouse_id = request.query_params.get('warehouse_id')
        result = services.get_inventory_valuation(
            warehouse_id=int(warehouse_id) if warehouse_id else None
        )
        return Response(result)


class PurchaseOrderSummaryReportView(APIView):
    """GET /api/v1/reports/purchase-orders/ - PO summary report."""

    def get_permissions(self):
        return [IsProcurementManagerOrAdmin()]

    def get(self, request):
        result = services.get_purchase_order_summary(
            start_date=request.query_params.get('start_date'),
            end_date=request.query_params.get('end_date'),
            supplier_id=request.query_params.get('supplier_id'),
            status=request.query_params.get('status'),
        )
        return Response(result)


class SalesOrderSummaryReportView(APIView):
    """GET /api/v1/reports/sales-orders/ - Sales order summary report."""

    def get_permissions(self):
        return [IsWarehouseManagerOrAdmin()]

    def get(self, request):
        result = services.get_sales_order_summary(
            start_date=request.query_params.get('start_date'),
            end_date=request.query_params.get('end_date'),
            warehouse_id=request.query_params.get('warehouse_id'),
            status=request.query_params.get('status'),
        )
        return Response(result)
