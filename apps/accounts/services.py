"""
Business logic for accounts app.
"""
import logging
from django.utils import timezone
from django.contrib.auth import authenticate

from rest_framework_simplejwt.tokens import RefreshToken

from core.exceptions import ResourceNotFoundException, InvalidOperationException
from .models import User

logger = logging.getLogger(__name__)


def register_user(data: dict) -> User:
    """Create a new user account."""
    from .serializers import UserRegistrationSerializer
    serializer = UserRegistrationSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.save()


def login_user(email: str, password: str) -> dict:
    """
    Authenticate user with email and password.
    Updates last_login_at on success.
    Returns token pair and user info.
    """
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return None

    if not user.check_password(password):
        return None

    if not user.is_active:
        raise InvalidOperationException('Your account has been deactivated.')

    # Update last login timestamp
    user.last_login_at = timezone.now()
    user.save(update_fields=['last_login_at'])

    # Generate JWT tokens
    refresh = RefreshToken.for_user(user)
    return {
        'access_token': str(refresh.access_token),
        'refresh_token': str(refresh),
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
    }


def change_password(user: User, old_password: str, new_password: str) -> None:
    """Change user password after validating the old password."""
    if not user.check_password(old_password):
        raise InvalidOperationException('Old password is incorrect.')
    user.set_password(new_password)
    user.save(update_fields=['password'])
    logger.info("Password changed for user: %s", user.email)
