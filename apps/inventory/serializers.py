"""Inventory serializers."""
from rest_framework import serializers
from .models import Inventory, InventoryTransaction, TransactionType


class InventoryAdjustSerializer(serializers.Serializer):
    """Request serializer for inventory adjustment."""
    product_id = serializers.IntegerField(required=True, allow_null=False)
    warehouse_id = serializers.IntegerField(required=True, allow_null=False)
    transaction_type = serializers.ChoiceField(
        choices=TransactionType.choices,
        required=True,
        allow_null=False,
        allow_blank=False,
    )
    quantity = serializers.IntegerField(required=True, allow_null=False)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def validate_quantity(self, value):
        if value == 0:
            raise serializers.ValidationError('Quantity must not be zero.')
        return value


class InventoryTransferSerializer(serializers.Serializer):
    """Request serializer for inventory transfer."""
    product_id = serializers.IntegerField(required=True, allow_null=False)
    source_warehouse_id = serializers.IntegerField(required=True, allow_null=False)
    destination_warehouse_id = serializers.IntegerField(required=True, allow_null=False)
    quantity = serializers.IntegerField(required=True, allow_null=False)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError('Quantity must be greater than zero.')
        return value


class InventoryTransactionSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    warehouse_code = serializers.CharField(source='warehouse.warehouse_code', read_only=True)
    performed_by_username = serializers.CharField(source='performed_by.username', read_only=True)

    class Meta:
        model = InventoryTransaction
        fields = [
            'id', 'product', 'product_sku', 'warehouse', 'warehouse_code',
            'transaction_type', 'quantity', 'reference_id',
            'performed_by', 'performed_by_username', 'notes', 'created_at',
        ]


class InventorySerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)

    class Meta:
        model = Inventory
        fields = [
            'id', 'product', 'product_sku', 'product_name',
            'warehouse', 'warehouse_name',
            'quantity_available', 'quantity_reserved', 'quantity_damaged',
            'last_updated_at',
        ]
