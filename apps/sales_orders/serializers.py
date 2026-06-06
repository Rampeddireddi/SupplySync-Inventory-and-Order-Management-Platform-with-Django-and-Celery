"""Sales Order serializers."""
from rest_framework import serializers
from .models import SalesOrder, SalesOrderItem


class SalesOrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)

    class Meta:
        model = SalesOrderItem
        fields = [
            'id', 'product', 'product_name', 'product_sku',
            'quantity', 'unit_price', 'total_price', 'created_at',
        ]
        extra_kwargs = {
            'product': {'required': True, 'allow_null': False},
            'quantity': {'required': True, 'allow_null': False},
            'unit_price': {'required': True, 'allow_null': False},
            'total_price': {'required': False, 'allow_null': False},
        }


class SalesOrderCreateItemSerializer(serializers.Serializer):
    product = serializers.IntegerField(required=True, allow_null=False)
    quantity = serializers.IntegerField(required=True, allow_null=False)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=True, allow_null=False)

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError('Quantity must be greater than zero.')
        return value

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError('Unit price must be non-negative.')
        return value


class SalesOrderSerializer(serializers.ModelSerializer):
    items = SalesOrderItemSerializer(many=True, read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)

    class Meta:
        model = SalesOrder
        fields = [
            'id', 'order_number', 'customer_name', 'customer_email',
            'customer_phone', 'shipping_address', 'warehouse', 'warehouse_name',
            'status', 'total_amount', 'dispatched_at', 'delivered_at',
            'created_by', 'created_by_username', 'notes', 'items',
            'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'warehouse': {'required': True, 'allow_null': False},
            'customer_name': {'required': True, 'allow_null': False, 'allow_blank': False},
            'customer_email': {'required': True, 'allow_null': False, 'allow_blank': False},
            'customer_phone': {'required': True, 'allow_null': False, 'allow_blank': False},
            'shipping_address': {'required': True, 'allow_null': False, 'allow_blank': False},
        }


class SalesOrderCreateSerializer(serializers.Serializer):
    customer_name = serializers.CharField(required=True, allow_null=False, allow_blank=False)
    customer_email = serializers.EmailField(required=True, allow_null=False, allow_blank=False)
    customer_phone = serializers.CharField(required=True, allow_null=False, allow_blank=False)
    shipping_address = serializers.CharField(required=True, allow_null=False, allow_blank=False)
    warehouse = serializers.IntegerField(required=True, allow_null=False)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    items = SalesOrderCreateItemSerializer(many=True, required=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError('At least one item is required.')
        return value


class SalesOrderCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_null=True, allow_blank=True)
