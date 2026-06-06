"""Category views."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsAdminUser, IsWarehouseManagerOrAdmin
from .serializers import CategorySerializer, CategoryTreeSerializer
from . import services


class CategoryListCreateView(APIView):
    """
    GET  /api/v1/categories/ - List all categories
    POST /api/v1/categories/ - Create a new category
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get(self, request):
        from .models import Category
        categories = Category.objects.all()
        serializer = CategorySerializer(categories, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = services.create_category(serializer.validated_data)
        return Response(CategorySerializer(category).data, status=status.HTTP_201_CREATED)


class CategoryTreeView(APIView):
    """GET /api/v1/categories/tree/ - Return full category tree."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tree = services.get_category_tree()
        return Response(tree)


class CategoryDetailView(APIView):
    """
    GET    /api/v1/categories/<pk>/
    PUT    /api/v1/categories/<pk>/
    DELETE /api/v1/categories/<pk>/
    """

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get(self, request, pk):
        from .models import Category
        from core.exceptions import ResourceNotFoundException
        try:
            category = Category.objects.get(pk=pk)
        except Category.DoesNotExist:
            raise ResourceNotFoundException(f'Category with id {pk} not found.')
        return Response(CategorySerializer(category).data)

    def put(self, request, pk):
        serializer = CategorySerializer(data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        category = services.update_category(pk, serializer.validated_data)
        return Response(CategorySerializer(category).data)

    def patch(self, request, pk):
        serializer = CategorySerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        category = services.update_category(pk, serializer.validated_data)
        return Response(CategorySerializer(category).data)

    def delete(self, request, pk):
        services.delete_category(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
