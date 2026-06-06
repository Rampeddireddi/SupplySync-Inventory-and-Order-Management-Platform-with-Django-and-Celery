"""Product views."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from core.permissions import IsAdminUser, IsWarehouseManagerOrAdmin
from core.pagination import StandardResultsPagination
from .filters import ProductFilter
from .serializers import ProductSerializer
from . import services


class ProductListCreateView(APIView):
    """
    GET  /api/v1/products/ - Paginated, filterable product list
    POST /api/v1/products/ - Create a new product
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsWarehouseManagerOrAdmin()]
        return [IsAuthenticated()]

    def get(self, request):
        from .models import Product
        qs = Product.objects.select_related('category').all()

        # Apply filters manually using ProductFilter
        f = ProductFilter(request.query_params, queryset=qs)
        qs = f.qs

        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = ProductSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = ProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = services.create_product(serializer.validated_data)
        return Response(ProductSerializer(product).data, status=status.HTTP_201_CREATED)


class ProductDetailView(APIView):
    """
    GET    /api/v1/products/<pk>/ - Product detail with inventory
    PUT    /api/v1/products/<pk>/ - Update product
    DELETE /api/v1/products/<pk>/ - Soft-delete product
    """

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsWarehouseManagerOrAdmin()]
        return [IsAuthenticated()]

    def get(self, request, pk):
        result = services.get_product_with_inventory(pk)
        return Response(result)

    def put(self, request, pk):
        serializer = ProductSerializer(data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        product = services.update_product(pk, serializer.validated_data)
        return Response(ProductSerializer(product).data)

    def patch(self, request, pk):
        serializer = ProductSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        product = services.update_product(pk, serializer.validated_data)
        return Response(ProductSerializer(product).data)

    def delete(self, request, pk):
        services.delete_product(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
