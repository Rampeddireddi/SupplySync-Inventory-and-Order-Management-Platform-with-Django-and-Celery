"""
Warehouse views - HTTP layer only.
All business logic delegated to services.py.
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from core.permissions import IsAdminUser, IsWarehouseManagerOrAdmin
from core.pagination import StandardResultsPagination

from .filters import WarehouseFilter
from .serializers import WarehouseSerializer, WarehouseDetailSerializer
from . import services


class WarehouseListCreateView(APIView):
    """
    GET  /api/v1/warehouses/ - List all active warehouses
    POST /api/v1/warehouses/ - Create a new warehouse
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [__import__('rest_framework.permissions', fromlist=['IsAuthenticated']).IsAuthenticated()]

    def get(self, request):
        filters = {
            'city': request.query_params.get('city'),
            'state': request.query_params.get('state'),
        }
        warehouses = services.list_warehouses({k: v for k, v in filters.items() if v})

        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(warehouses, request)
        serializer = WarehouseSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = WarehouseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        warehouse = services.create_warehouse(serializer.validated_data)
        return Response(WarehouseSerializer(warehouse).data, status=status.HTTP_201_CREATED)


class WarehouseDetailView(APIView):
    """
    GET    /api/v1/warehouses/<pk>/ - Retrieve warehouse with summary
    PUT    /api/v1/warehouses/<pk>/ - Update warehouse
    DELETE /api/v1/warehouses/<pk>/ - Soft delete warehouse
    """

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get(self, request, pk):
        result = services.get_warehouse_with_summary(pk)
        serializer = WarehouseDetailSerializer(result)
        return Response(serializer.data)

    def put(self, request, pk):
        serializer = WarehouseSerializer(data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        warehouse = services.update_warehouse(pk, serializer.validated_data)
        return Response(WarehouseSerializer(warehouse).data)

    def patch(self, request, pk):
        serializer = WarehouseSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        warehouse = services.update_warehouse(pk, serializer.validated_data)
        return Response(WarehouseSerializer(warehouse).data)

    def delete(self, request, pk):
        services.delete_warehouse(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
