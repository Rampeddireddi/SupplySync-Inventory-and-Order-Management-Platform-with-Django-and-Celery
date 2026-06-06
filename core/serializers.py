"""Shared base serializer for SupplySync."""
from rest_framework import serializers


class BaseModelSerializer(serializers.ModelSerializer):
    """Base serializer with common fields."""
    pass
