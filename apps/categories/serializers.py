"""Category serializers."""
from rest_framework import serializers
from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            'id', 'category_code', 'name', 'description',
            'parent_category', 'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'category_code': {'required': False, 'allow_null': False, 'allow_blank': False},
            'name': {'required': True, 'allow_null': False, 'allow_blank': False},
            'description': {'required': False, 'allow_null': True, 'allow_blank': True},
            'parent_category': {'required': False, 'allow_null': True},
        }


class CategoryTreeSerializer(serializers.ModelSerializer):
    """Recursive serializer for nested category tree."""
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'category_code', 'name', 'description', 'children']

    def get_children(self, obj):
        children = obj.children.filter(is_deleted=False)
        return CategoryTreeSerializer(children, many=True).data
