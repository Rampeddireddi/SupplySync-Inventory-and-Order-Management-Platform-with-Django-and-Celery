"""Purchase Order serializers."""
from rest_framework import serializers
from .models import PurchaseOrder, PurchaseOrderItem


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)

    class Meta:
        model = PurchaseOrderItem
        fields = [
            'id', 'product', 'product_name', 'product_sku',
            'quantity_ordered', 'quantity_received',
            'unit_price', 'total_price', 'created_at',
        ]
        extra_kwargs = {
            'product': {'required': True, 'allow_null': False},
            'quantity_ordered': {'required': True, 'allow_null': False},
            'unit_price': {'required': True, 'allow_null': False},
            'total_price': {'required': False, 'allow_null': False},
        }

    def validate_quantity_ordered(self, value):
        if value <= 0:
            raise serializers.ValidationError('Quantity must be greater than zero.')
        return value

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError('Unit price must be non-negative.')
        return value


class PurchaseOrderCreateItemSerializer(serializers.Serializer):
    """Nested serializer for items when creating a PO."""
    product = serializers.IntegerField(required=True, allow_null=False)
    quantity_ordered = serializers.IntegerField(required=True, allow_null=False)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=True, allow_null=False)

    def validate_quantity_ordered(self, value):
        if value <= 0:
            raise serializers.ValidationError('Quantity must be greater than zero.')
        return value

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError('Unit price must be non-negative.')
        return value


class PurchaseOrderSerializer(serializers.ModelSerializer):
    items = PurchaseOrderItemSerializer(many=True, read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    approved_by_username = serializers.CharField(
        source='approved_by.username', read_only=True, allow_null=True
    )
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            'id', 'po_number', 'supplier', 'supplier_name', 'warehouse', 'warehouse_name',
            'status', 'total_amount', 'expected_delivery_date', 'actual_delivery_date',
            'created_by', 'created_by_username', 'approved_by', 'approved_by_username',
            'notes', 'items', 'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'supplier': {'required': True, 'allow_null': False},
            'warehouse': {'required': True, 'allow_null': False},
            'expected_delivery_date': {'required': False, 'allow_null': True},
            'notes': {'required': False, 'allow_null': True, 'allow_blank': True},
        }


class PurchaseOrderCreateSerializer(serializers.Serializer):
    """Serializer for creating a PO."""
    supplier = serializers.IntegerField(required=True, allow_null=False)
    warehouse = serializers.IntegerField(required=True, allow_null=False)
    expected_delivery_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    items = PurchaseOrderCreateItemSerializer(many=True, required=False)


class ReceiveItemSerializer(serializers.Serializer):
    po_item_id = serializers.IntegerField(required=True, allow_null=False)
    quantity_received = serializers.IntegerField(required=True, allow_null=False)

    def validate_quantity_received(self, value):
        if value <= 0:
            raise serializers.ValidationError('Quantity received must be greater than zero.')
        return value


class PurchaseOrderReceiveSerializer(serializers.Serializer):
    items = ReceiveItemSerializer(many=True, required=True)
    actual_delivery_date = serializers.DateField(required=False, allow_null=True)


class PurchaseOrderCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_null=True, allow_blank=True)
