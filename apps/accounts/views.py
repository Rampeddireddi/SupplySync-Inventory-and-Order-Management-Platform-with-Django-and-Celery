"""
Authentication views for SupplySync.
All business logic is delegated to services.py.
"""
import logging
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from core.throttles import LoginRateLimitThrottle, TooManyLoginAttemptsException
from .serializers import (
    UserRegistrationSerializer,
    LoginSerializer,
    ChangePasswordSerializer,
)
from .services import login_user, change_password

logger = logging.getLogger(__name__)


class RegisterView(APIView):
    """Register a new user account."""
    permission_classes = [AllowAny]
    throttle_classes = []

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(serializer.to_representation(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Authenticate user and return JWT tokens."""
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateLimitThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        result = login_user(email, password)

        if result is None:
            # Record failed attempt
            LoginRateLimitThrottle.record_failed_attempt(request)
            return Response(
                {
                    'timestamp': None,
                    'status': 401,
                    'error_code': 'INVALID_CREDENTIALS',
                    'message': 'Invalid email or password.',
                    'path': request.path,
                    'errors': [],
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Successful login - clear rate limit
        LoginRateLimitThrottle.clear_failed_attempts(request)
        return Response(result, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """Blacklist the refresh token to log out."""
    permission_classes = [IsAuthenticated]
    throttle_classes = []

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except TokenError:
            pass  # Already blacklisted or invalid - still return 200
        return Response({'message': 'Successfully logged out.'}, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """Change authenticated user's password."""
    permission_classes = [IsAuthenticated]
    throttle_classes = []

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        change_password(
            user=request.user,
            old_password=serializer.validated_data['old_password'],
            new_password=serializer.validated_data['new_password'],
        )
        return Response({'message': 'Password changed successfully.'}, status=status.HTTP_200_OK)
