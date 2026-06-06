"""Supplier business logic."""
import logging
from django.core.cache import cache

from core.utils import generate_supplier_code
from core.exceptions import ResourceNotFoundException, DuplicateResourceException
from core.constants import SUPPLIER_CACHE_TTL, SUPPLIER_DETAIL_KEY

from .models import Supplier

logger = logging.getLogger(__name__)


def create_supplier(data: dict) -> Supplier:
    """Create a supplier with auto-generated code."""
    if not data.get('supplier_code'):
        while True:
            code = generate_supplier_code()
            if not Supplier.all_objects.filter(supplier_code=code).exists():
                data['supplier_code'] = code
                break
    else:
        if Supplier.all_objects.filter(supplier_code=data['supplier_code']).exists():
            raise DuplicateResourceException(
                f"Supplier with code '{data['supplier_code']}' already exists."
            )

    supplier = Supplier.objects.create(**data)
    logger.info("Supplier created: %s", supplier.supplier_code)
    return supplier


def update_supplier(supplier_id: int, data: dict) -> Supplier:
    """Update supplier details."""
    try:
        supplier = Supplier.objects.get(pk=supplier_id)
    except Supplier.DoesNotExist:
        raise ResourceNotFoundException(f'Supplier with id {supplier_id} not found.')

    for field, value in data.items():
        setattr(supplier, field, value)
    supplier.save()

    cache.delete(SUPPLIER_DETAIL_KEY.replace('{supplier_id}', str(supplier_id)))
    return supplier


def get_supplier_by_id(supplier_id: int) -> Supplier:
    """Get a supplier by ID. Cached in Redis."""
    cache_key = SUPPLIER_DETAIL_KEY.replace('{supplier_id}', str(supplier_id))
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        supplier = Supplier.objects.get(pk=supplier_id)
    except Supplier.DoesNotExist:
        raise ResourceNotFoundException(f'Supplier with id {supplier_id} not found.')

    cache.set(cache_key, supplier, SUPPLIER_CACHE_TTL)
    return supplier


def list_suppliers(filters: dict, page: int, page_size: int):
    """Return a queryset of suppliers with optional filters."""
    qs = Supplier.objects.all()
    if filters.get('is_active') is not None:
        qs = qs.filter(is_active=filters['is_active'])
    if filters.get('city'):
        qs = qs.filter(city__iexact=filters['city'])
    if filters.get('state'):
        qs = qs.filter(state__iexact=filters['state'])
    return qs


def delete_supplier(supplier_id: int) -> None:
    """Soft-delete a supplier."""
    try:
        supplier = Supplier.objects.get(pk=supplier_id)
    except Supplier.DoesNotExist:
        raise ResourceNotFoundException(f'Supplier with id {supplier_id} not found.')
    supplier.soft_delete()
    cache.delete(SUPPLIER_DETAIL_KEY.replace('{supplier_id}', str(supplier_id)))
