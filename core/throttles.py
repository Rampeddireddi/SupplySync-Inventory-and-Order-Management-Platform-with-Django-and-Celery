"""
Redis-based rate limiter for login endpoint.
"""
import logging
from django.core.cache import cache
from rest_framework.throttling import BaseThrottle
from rest_framework.exceptions import APIException
from rest_framework import status

from core.constants import LOGIN_RATE_LIMIT_KEY, LOGIN_MAX_ATTEMPTS, LOGIN_RATE_LIMIT_TTL

logger = logging.getLogger(__name__)


class TooManyLoginAttemptsException(APIException):
    status_code = 429
    default_code = 'TOO_MANY_LOGIN_ATTEMPTS'
    default_detail = 'Too many failed login attempts. Please try again later.'


class LoginRateLimitThrottle(BaseThrottle):
    """
    Custom throttle for login endpoint.
    Tracks failed attempts per IP address using Redis.
    Max 5 failed attempts per 15-minute window.
    """

    def get_cache_key(self, request):
        ip = self.get_ident(request)
        return LOGIN_RATE_LIMIT_KEY.replace('{ip}', ip)

    def allow_request(self, request, view):
        """
        Called before the view processes the request.
        We only block if the IP has exceeded the failed attempt threshold.
        The actual counting happens in the view after a failed attempt.
        """
        cache_key = self.get_cache_key(request)
        attempts = cache.get(cache_key, 0)
        if attempts >= LOGIN_MAX_ATTEMPTS:
            raise TooManyLoginAttemptsException()
        return True

    def wait(self):
        return LOGIN_RATE_LIMIT_TTL

    @staticmethod
    def record_failed_attempt(request):
        """Increment failed login counter for the IP. Call this on failed login."""
        ip = LoginRateLimitThrottle().get_ident(request)
        cache_key = LOGIN_RATE_LIMIT_KEY.replace('{ip}', ip)
        try:
            cache.incr(cache_key)
        except ValueError:
            # Key doesn't exist, create it
            cache.set(cache_key, 1, LOGIN_RATE_LIMIT_TTL)

    @staticmethod
    def clear_failed_attempts(request):
        """Clear failed login counter for the IP. Call this on successful login."""
        ip = LoginRateLimitThrottle().get_ident(request)
        cache_key = LOGIN_RATE_LIMIT_KEY.replace('{ip}', ip)
        cache.delete(cache_key)
