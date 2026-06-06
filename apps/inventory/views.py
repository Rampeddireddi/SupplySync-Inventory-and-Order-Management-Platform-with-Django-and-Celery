"""Inventory views."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsWarehouseManagerOrAdmin, IsWarehouseManagerOrAdminOrStaff
from core.pagination import StandardResultsPagination
from .serializers import (
    InventoryAdjustSerializer,
    InventoryTransferSerializer,
    InventoryTransactionSerializer,
    InventorySerializer,
)
from . import services


class InventoryAdjustView(APIView):
    """POST /api/v1/inventory/adjust/ - Adjust inventory."""
    permission_classes = [IsWarehouseManagerOrAdminOrStaff]

    def post(self, request):
        serializer = InventoryAdjustSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tx = services.adjust_inventory(
            data=serializer.validated_data,
            performed_by_user_id=request.user.id,
        )
        return Response(InventoryTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)


class InventoryTransferView(APIView):
    """POST /api/v1/inventory/transfer/ - Transfer stock between warehouses."""
    permission_classes = [IsWarehouseManagerOrAdminOrStaff]

    def post(self, request):
        serializer = InventoryTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = services.transfer_inventory(
            data=serializer.validated_data,
            performed_by_user_id=request.user.id,
        )
        return Response(result, status=status.HTTP_201_CREATED)


class LowStockAlertView(APIView):
    """GET /api/v1/inventory/low-stock/ - Products below reorder level."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        alerts = services.get_low_stock_alerts()
        return Response({'count': len(alerts), 'results': alerts})


class WarehouseInventoryView(APIView):
    """GET /api/v1/inventory/warehouse/<warehouse_id>/ - Inventory snapshot for a warehouse."""
    permission_classes = [IsAuthenticated]

    def get(self, request, warehouse_id):
        qs = services.get_warehouse_inventory(warehouse_id)
        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = InventorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
