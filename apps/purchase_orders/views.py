"""Purchase Order views."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import (
    IsAdminUser,
    IsWarehouseManagerOrAdmin,
    IsProcurementManagerOrAdmin,
)
from core.pagination import StandardResultsPagination
from .serializers import (
    PurchaseOrderSerializer,
    PurchaseOrderCreateSerializer,
    PurchaseOrderReceiveSerializer,
    PurchaseOrderCancelSerializer,
)
from . import services


class PurchaseOrderListCreateView(APIView):
    """
    GET  /api/v1/purchase-orders/ - List POs
    POST /api/v1/purchase-orders/ - Create PO
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsProcurementManagerOrAdmin()]
        return [IsAuthenticated()]

    def get(self, request):
        from .models import PurchaseOrder
        qs = PurchaseOrder.objects.select_related(
            'supplier', 'warehouse', 'created_by', 'approved_by'
        ).prefetch_related('items')

        # Basic filters
        supplier_id = request.query_params.get('supplier_id')
        warehouse_id = request.query_params.get('warehouse_id')
        status_filter = request.query_params.get('status')

        if supplier_id:
            qs = qs.filter(supplier_id=supplier_id)
        if warehouse_id:
            qs = qs.filter(warehouse_id=warehouse_id)
        if status_filter:
            qs = qs.filter(status=status_filter)

        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = PurchaseOrderSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = PurchaseOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        po = services.create_purchase_order(
            data=serializer.validated_data,
            created_by_user_id=request.user.id,
        )
        return Response(
            PurchaseOrderSerializer(po).data,
            status=status.HTTP_201_CREATED,
        )


class PurchaseOrderDetailView(APIView):
    """GET /api/v1/purchase-orders/<pk>/ - Retrieve a PO."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from .models import PurchaseOrder
        from core.exceptions import ResourceNotFoundException
        try:
            po = PurchaseOrder.objects.select_related(
                'supplier', 'warehouse', 'created_by', 'approved_by'
            ).prefetch_related('items__product').get(pk=pk)
        except PurchaseOrder.DoesNotExist:
            raise ResourceNotFoundException(f'Purchase Order with id {pk} not found.')
        return Response(PurchaseOrderSerializer(po).data)


class PurchaseOrderSubmitView(APIView):
    """POST /api/v1/purchase-orders/<pk>/submit/ - Submit PO for approval."""
    permission_classes = [IsProcurementManagerOrAdmin]

    def post(self, request, pk):
        po = services.submit_purchase_order(pk)
        return Response(PurchaseOrderSerializer(po).data)


class PurchaseOrderApproveView(APIView):
    """POST /api/v1/purchase-orders/<pk>/approve/ - Approve a PO."""
    permission_classes = [IsWarehouseManagerOrAdmin]

    def post(self, request, pk):
        po = services.approve_purchase_order(pk, request.user.id)
        return Response(PurchaseOrderSerializer(po).data)


class PurchaseOrderReceiveView(APIView):
    """POST /api/v1/purchase-orders/<pk>/receive/ - Record receipt of goods."""
    permission_classes = [IsWarehouseManagerOrAdmin]

    def post(self, request, pk):
        serializer = PurchaseOrderReceiveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        po = services.receive_purchase_order(pk, serializer.validated_data, request.user.id)
        return Response(PurchaseOrderSerializer(po).data)


class PurchaseOrderCancelView(APIView):
    """POST /api/v1/purchase-orders/<pk>/cancel/ - Cancel a PO."""
    permission_classes = [IsProcurementManagerOrAdmin]

    def post(self, request, pk):
        serializer = PurchaseOrderCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get('reason', '')
        po = services.cancel_purchase_order(pk, reason)
        return Response(PurchaseOrderSerializer(po).data)
