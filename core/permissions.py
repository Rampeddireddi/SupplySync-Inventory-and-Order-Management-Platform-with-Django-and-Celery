"""
Role-based access control permission classes for SupplySync.
"""
from rest_framework.permissions import BasePermission
from apps.accounts.models import UserRole


class IsAdminUser(BasePermission):
    """Allows access only to ADMIN users."""
    message = 'Only administrators are allowed to perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.ADMIN
        )


class IsWarehouseManagerOrAdmin(BasePermission):
    """Allows access to WAREHOUSE_MANAGER or ADMIN users."""
    message = 'Only warehouse managers or administrators are allowed to perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in [UserRole.ADMIN, UserRole.WAREHOUSE_MANAGER]
        )


class IsProcurementManagerOrAdmin(BasePermission):
    """Allows access to PROCUREMENT_MANAGER or ADMIN users."""
    message = 'Only procurement managers or administrators are allowed to perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in [UserRole.ADMIN, UserRole.PROCUREMENT_MANAGER]
        )


class IsWarehouseManagerOrAdminOrStaff(BasePermission):
    """Allows access to WAREHOUSE_MANAGER, ADMIN, or STAFF users."""
    message = 'Only warehouse staff, managers, or administrators are allowed to perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in [UserRole.ADMIN, UserRole.WAREHOUSE_MANAGER, UserRole.STAFF]
        )


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission that allows access only to the owner or admin.
    Dynamically checks for created_by or performed_by fields on the object.
    """
    message = 'You do not have permission to access this resource.'

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.user.role == UserRole.ADMIN:
            return True

        # Check for created_by field
        if hasattr(obj, 'created_by') and obj.created_by == request.user:
            return True

        # Check for performed_by field
        if hasattr(obj, 'performed_by') and obj.performed_by == request.user:
            return True

        return False
