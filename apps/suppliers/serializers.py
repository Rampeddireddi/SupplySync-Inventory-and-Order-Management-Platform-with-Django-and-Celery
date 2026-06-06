"""Supplier serializers."""
from rest_framework import serializers
from .models import Supplier


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            'id', 'supplier_code', 'name', 'contact_person', 'email',
            'phone', 'address', 'city', 'state', 'pincode', 'gstin',
            'is_active', 'created_at', 'updated_at',
        ]
        extra_kwargs = {
            'supplier_code': {'required': False, 'allow_null': False, 'allow_blank': False},
            'name': {'required': True, 'allow_null': False, 'allow_blank': False},
            'contact_person': {'required': True, 'allow_null': False, 'allow_blank': False},
            'email': {'required': True, 'allow_null': False, 'allow_blank': False},
            'phone': {'required': True, 'allow_null': False, 'allow_blank': False},
            'address': {'required': True, 'allow_null': False, 'allow_blank': False},
            'city': {'required': True, 'allow_null': False, 'allow_blank': False},
            'state': {'required': True, 'allow_null': False, 'allow_blank': False},
            'pincode': {'required': True, 'allow_null': False, 'allow_blank': False},
            'gstin': {'required': False, 'allow_null': True, 'allow_blank': True},
        }
