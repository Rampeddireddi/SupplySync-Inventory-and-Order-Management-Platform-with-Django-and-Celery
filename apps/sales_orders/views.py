"""Sales Order views."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsWarehouseManagerOrAdmin, IsWarehouseManagerOrAdminOrStaff
from core.pagination import StandardResultsPagination
from .serializers import (
    SalesOrderSerializer,
    SalesOrderCreateSerializer,
    SalesOrderCancelSerializer,
)
from . import services


class SalesOrderListCreateView(APIView):
    """
    GET  /api/v1/sales-orders/ - List sales orders
    POST /api/v1/sales-orders/ - Create a sales order
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsWarehouseManagerOrAdminOrStaff()]
        return [IsAuthenticated()]

    def get(self, request):
        from .models import SalesOrder
        qs = SalesOrder.objects.select_related(
            'warehouse', 'created_by'
        ).prefetch_related('items__product').all()

        # Filters
        warehouse_id = request.query_params.get('warehouse_id')
        status_filter = request.query_params.get('status')
        if warehouse_id:
            qs = qs.filter(warehouse_id=warehouse_id)
        if status_filter:
            qs = qs.filter(status=status_filter)

        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = SalesOrderSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = SalesOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        so = services.create_sales_order(
            data=serializer.validated_data,
            created_by_user_id=request.user.id,
        )
        return Response(SalesOrderSerializer(so).data, status=status.HTTP_201_CREATED)


class SalesOrderDetailView(APIView):
    """GET /api/v1/sales-orders/<pk>/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from .models import SalesOrder
        from core.exceptions import ResourceNotFoundException
        try:
            so = SalesOrder.objects.select_related(
                'warehouse', 'created_by'
            ).prefetch_related('items__product').get(pk=pk)
        except SalesOrder.DoesNotExist:
            raise ResourceNotFoundException(f'Sales Order with id {pk} not found.')
        return Response(SalesOrderSerializer(so).data)


class SalesOrderDispatchView(APIView):
    """POST /api/v1/sales-orders/<pk>/dispatch/"""
    permission_classes = [IsWarehouseManagerOrAdminOrStaff]

    def post(self, request, pk):
        so = services.dispatch_sales_order(pk)
        return Response(SalesOrderSerializer(so).data)


class SalesOrderDeliverView(APIView):
    """POST /api/v1/sales-orders/<pk>/deliver/"""
    permission_classes = [IsWarehouseManagerOrAdminOrStaff]

    def post(self, request, pk):
        so = services.deliver_sales_order(pk)
        return Response(SalesOrderSerializer(so).data)


class SalesOrderCancelView(APIView):
    """POST /api/v1/sales-orders/<pk>/cancel/"""
    permission_classes = [IsWarehouseManagerOrAdminOrStaff]

    def post(self, request, pk):
        serializer = SalesOrderCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get('reason', '')
        so = services.cancel_sales_order(pk, reason)
        return Response(SalesOrderSerializer(so).data)
