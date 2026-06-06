"""
Business logic for warehouse management.
"""
import logging
from django.core.cache import cache
from django.db.models import Count, Sum, Q

from core.utils import generate_warehouse_code
from core.exceptions import (
    ResourceNotFoundException,
    DuplicateResourceException,
    InvalidOperationException,
)
from core.constants import (
    WAREHOUSE_CACHE_TTL,
    WAREHOUSE_LIST_CACHE_TTL,
    WAREHOUSE_DETAIL_KEY,
    WAREHOUSE_LIST_KEY,
)

from .models import Warehouse

logger = logging.getLogger(__name__)


def create_warehouse(data: dict) -> Warehouse:
    """
    Create a new warehouse.
    Auto-generates warehouse_code if not provided.
    """
    # Invalidate list cache
    cache.delete(WAREHOUSE_LIST_KEY)

    if not data.get('warehouse_code'):
        # Auto-generate unique code
        while True:
            code = generate_warehouse_code()
            if not Warehouse.all_objects.filter(warehouse_code=code).exists():
                data['warehouse_code'] = code
                break
    else:
        if Warehouse.all_objects.filter(warehouse_code=data['warehouse_code']).exists():
            raise DuplicateResourceException(
                f"Warehouse with code '{data['warehouse_code']}' already exists."
            )

    warehouse = Warehouse.objects.create(**data)
    logger.info("Warehouse created: %s", warehouse.warehouse_code)
    return warehouse


def get_warehouse_with_summary(warehouse_id: int) -> dict:
    """
    Retrieve a warehouse by ID with inventory summary.
    Cached in Redis.
    """
    cache_key = WAREHOUSE_DETAIL_KEY.replace('{warehouse_id}', str(warehouse_id))
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        warehouse = Warehouse.objects.get(pk=warehouse_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Warehouse with id {warehouse_id} not found.')

    from apps.inventory.models import Inventory
    inventory_qs = Inventory.objects.filter(warehouse=warehouse)
    total_products = inventory_qs.count()
    total_quantity = inventory_qs.aggregate(total=Sum('quantity_available'))['total'] or 0

    result = {
        'id': warehouse.id,
        'warehouse_code': warehouse.warehouse_code,
        'name': warehouse.name,
        'location': warehouse.location,
        'city': warehouse.city,
        'state': warehouse.state,
        'pincode': warehouse.pincode,
        'capacity': warehouse.capacity,
        'is_active': warehouse.is_active,
        'created_at': warehouse.created_at,
        'updated_at': warehouse.updated_at,
        'summary': {
            'total_distinct_products': total_products,
            'total_quantity_available': total_quantity,
        },
    }
    cache.set(cache_key, result, WAREHOUSE_CACHE_TTL)
    return result


def update_warehouse(warehouse_id: int, data: dict) -> Warehouse:
    """
    Update warehouse details.
    warehouse_code cannot be changed after creation.
    """
    try:
        warehouse = Warehouse.objects.get(pk=warehouse_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Warehouse with id {warehouse_id} not found.')

    if 'warehouse_code' in data and data['warehouse_code'] != warehouse.warehouse_code:
        raise InvalidOperationException('WAREHOUSE_CODE_IMMUTABLE')

    for field, value in data.items():
        if field != 'warehouse_code':
            setattr(warehouse, field, value)
    warehouse.save()

    # Invalidate caches
    cache_key = WAREHOUSE_DETAIL_KEY.replace('{warehouse_id}', str(warehouse_id))
    cache.delete(cache_key)
    cache.delete(WAREHOUSE_LIST_KEY)

    return warehouse


def delete_warehouse(warehouse_id: int) -> None:
    """
    Soft-delete a warehouse.
    Cannot delete if it has active inventory.
    """
    try:
        warehouse = Warehouse.objects.get(pk=warehouse_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Warehouse with id {warehouse_id} not found.')

    from apps.inventory.models import Inventory
    active_inventory = Inventory.objects.filter(
        warehouse=warehouse,
    ).filter(
        Q(quantity_available__gt=0) | Q(quantity_reserved__gt=0)
    ).exists()

    if active_inventory:
        from core.exceptions import DuplicateResourceException
        from rest_framework.exceptions import APIException
        from rest_framework import status

        class WarehouseHasInventoryException(APIException):
            status_code = 409
            default_code = 'WAREHOUSE_HAS_ACTIVE_INVENTORY'
            default_detail = 'Cannot delete warehouse with active inventory.'

        raise WarehouseHasInventoryException()

    warehouse.soft_delete()

    # Invalidate caches
    cache_key = WAREHOUSE_DETAIL_KEY.replace('{warehouse_id}', str(warehouse_id))
    cache.delete(cache_key)
    cache.delete(WAREHOUSE_LIST_KEY)

    logger.info("Warehouse soft-deleted: %s", warehouse.warehouse_code)


def list_warehouses(filters: dict = None) -> object:
    """Return active warehouses with optional filtering."""
    qs = Warehouse.objects.filter(is_active=True)
    if filters:
        if filters.get('city'):
            qs = qs.filter(city__iexact=filters['city'])
        if filters.get('state'):
            qs = qs.filter(state__iexact=filters['state'])
    return qs
