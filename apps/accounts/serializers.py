"""
Serializers for accounts app.
"""
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, UserRole
from .validators import validate_password_strength


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    password = serializers.CharField(
        write_only=True,
        required=True,
        allow_null=False,
        allow_blank=False,
        style={'input_type': 'password'},
    )
    access_token = serializers.CharField(read_only=True)
    refresh_token = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'full_name', 'role',
                  'access_token', 'refresh_token']
        extra_kwargs = {
            'id': {'read_only': True},
            'username': {'required': True, 'allow_null': False, 'allow_blank': False},
            'email': {'required': True, 'allow_null': False, 'allow_blank': False},
            'full_name': {'required': True, 'allow_null': False, 'allow_blank': False},
            'role': {'required': False, 'allow_null': False, 'allow_blank': False},
        }

    def validate_password(self, value):
        return validate_password_strength(value)

    def validate_role(self, value):
        valid_roles = [choice[0] for choice in UserRole.choices]
        if value not in valid_roles:
            raise serializers.ValidationError(f'Invalid role. Must be one of: {", ".join(valid_roles)}')
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('A user with this username already exists.')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        refresh = RefreshToken.for_user(instance)
        rep['access_token'] = str(refresh.access_token)
        rep['refresh_token'] = str(refresh)
        return rep


class LoginSerializer(serializers.Serializer):
    """Serializer for user login."""
    email = serializers.EmailField(
        required=True,
        allow_null=False,
        allow_blank=False,
    )
    password = serializers.CharField(
        required=True,
        allow_null=False,
        allow_blank=False,
        write_only=True,
        style={'input_type': 'password'},
    )


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for changing a user's password."""
    old_password = serializers.CharField(
        required=True,
        allow_null=False,
        allow_blank=False,
        write_only=True,
        style={'input_type': 'password'},
    )
    new_password = serializers.CharField(
        required=True,
        allow_null=False,
        allow_blank=False,
        write_only=True,
        style={'input_type': 'password'},
    )

    def validate_new_password(self, value):
        return validate_password_strength(value)


class UserDetailSerializer(serializers.ModelSerializer):
    """Serializer for returning user details."""

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'full_name', 'role',
                  'is_active', 'last_login_at', 'created_at']
        read_only_fields = fields
