"""Product serializers."""
from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'sku', 'name', 'description', 'category', 'category_name',
            'unit_price', 'unit_of_measure', 'reorder_level', 'is_active',
            'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'sku': {'required': False, 'allow_null': False, 'allow_blank': False},
            'name': {'required': True, 'allow_null': False, 'allow_blank': False},
            'description': {'required': False, 'allow_null': True, 'allow_blank': True},
            'category': {'required': True, 'allow_null': False},
            'unit_price': {'required': True, 'allow_null': False},
            'unit_of_measure': {'required': True, 'allow_null': False, 'allow_blank': False},
            'reorder_level': {'required': False, 'allow_null': False},
        }

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError('Unit price must be non-negative.')
        return value

    def validate_reorder_level(self, value):
        if value < 0:
            raise serializers.ValidationError('Reorder level must be non-negative.')
        return value


class ProductDetailSerializer(serializers.Serializer):
    """Serializer for product with inventory levels by warehouse."""
    id = serializers.IntegerField()
    sku = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField(allow_null=True)
    category = serializers.IntegerField(source='category_id')
    category_name = serializers.CharField(source='category.name')
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_of_measure = serializers.CharField()
    reorder_level = serializers.IntegerField()
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    inventory_by_warehouse = serializers.ListField()
