"""Warehouse serializers."""
from rest_framework import serializers
from .models import Warehouse


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = [
            'id', 'warehouse_code', 'name', 'location', 'city', 'state',
            'pincode', 'capacity', 'is_active', 'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'warehouse_code': {'required': False, 'allow_null': False, 'allow_blank': False},
            'name': {'required': True, 'allow_null': False, 'allow_blank': False},
            'location': {'required': True, 'allow_null': False, 'allow_blank': False},
            'city': {'required': True, 'allow_null': False, 'allow_blank': False},
            'state': {'required': True, 'allow_null': False, 'allow_blank': False},
            'pincode': {'required': True, 'allow_null': False, 'allow_blank': False},
            'capacity': {'required': True, 'allow_null': False},
        }

    def validate_capacity(self, value):
        if value <= 0:
            raise serializers.ValidationError('Capacity must be greater than zero.')
        return value


class WarehouseDetailSerializer(serializers.Serializer):
    """Serializer for warehouse detail with inventory summary."""
    id = serializers.IntegerField()
    warehouse_code = serializers.CharField()
    name = serializers.CharField()
    location = serializers.CharField()
    city = serializers.CharField()
    state = serializers.CharField()
    pincode = serializers.CharField()
    capacity = serializers.IntegerField()
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    summary = serializers.DictField()
