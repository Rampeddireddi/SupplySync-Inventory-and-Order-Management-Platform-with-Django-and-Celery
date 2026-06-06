"""Supplier views."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsAdminUser, IsProcurementManagerOrAdmin
from core.pagination import StandardResultsPagination
from .serializers import SupplierSerializer
from . import services


class SupplierListCreateView(APIView):
    """
    GET  /api/v1/suppliers/ - List suppliers
    POST /api/v1/suppliers/ - Create supplier
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsProcurementManagerOrAdmin()]
        return [IsAuthenticated()]

    def get(self, request):
        filters = {k: v for k, v in request.query_params.items()}
        qs = services.list_suppliers(filters, page=1, page_size=20)
        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = SupplierSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = SupplierSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        supplier = services.create_supplier(serializer.validated_data)
        return Response(SupplierSerializer(supplier).data, status=status.HTTP_201_CREATED)


class SupplierDetailView(APIView):
    """
    GET    /api/v1/suppliers/<pk>/
    PUT    /api/v1/suppliers/<pk>/
    DELETE /api/v1/suppliers/<pk>/
    """

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsProcurementManagerOrAdmin()]
        return [IsAuthenticated()]

    def get(self, request, pk):
        supplier = services.get_supplier_by_id(pk)
        return Response(SupplierSerializer(supplier).data)

    def put(self, request, pk):
        serializer = SupplierSerializer(data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        supplier = services.update_supplier(pk, serializer.validated_data)
        return Response(SupplierSerializer(supplier).data)

    def patch(self, request, pk):
        serializer = SupplierSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        supplier = services.update_supplier(pk, serializer.validated_data)
        return Response(SupplierSerializer(supplier).data)

    def delete(self, request, pk):
        services.delete_supplier(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
