"""
Password strength validator for SupplySync.
"""
import re
from rest_framework import serializers


def validate_password_strength(password: str) -> str:
    """
    Validate that a password meets SupplySync strength requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 8:
        raise serializers.ValidationError(
            'Password must be at least 8 characters long.'
        )
    if not re.search(r'[A-Z]', password):
        raise serializers.ValidationError(
            'Password must contain at least one uppercase letter.'
        )
    if not re.search(r'\d', password):
        raise serializers.ValidationError(
            'Password must contain at least one digit.'
        )
    if not re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\;\'`~/]', password):
        raise serializers.ValidationError(
            'Password must contain at least one special character.'
        )
    return password
