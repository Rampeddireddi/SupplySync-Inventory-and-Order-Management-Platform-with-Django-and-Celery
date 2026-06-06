"""Product business logic."""
import logging
from django.core.cache import cache

from core.utils import generate_product_sku
from core.exceptions import ResourceNotFoundException, DuplicateResourceException
from core.constants import (
    PRODUCT_CACHE_TTL, PRODUCT_LIST_CACHE_TTL,
    PRODUCT_DETAIL_KEY, PRODUCT_LIST_KEY,
)

from .models import Product

logger = logging.getLogger(__name__)


def create_product(data: dict) -> Product:
    """Create a product. Auto-generates SKU if not provided."""
    cache.delete(PRODUCT_LIST_KEY)

    if not data.get('sku'):
        category = data.get('category')
        category_code = category.category_code if category else 'GEN'
        while True:
            sku = generate_product_sku(category_code)
            if not Product.all_objects.filter(sku=sku).exists():
                data['sku'] = sku
                break
    else:
        if Product.all_objects.filter(sku=data['sku']).exists():
            raise DuplicateResourceException(f"Product with SKU '{data['sku']}' already exists.")

    product = Product.objects.create(**data)
    logger.info("Product created: %s", product.sku)
    return product


def get_product_with_inventory(product_id: int) -> dict:
    """Return product detail with inventory levels across all warehouses. Cached."""
    cache_key = PRODUCT_DETAIL_KEY.replace('{product_id}', str(product_id))
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        product = Product.objects.select_related('category').get(pk=product_id)
    except Product.DoesNotExist:
        raise ResourceNotFoundException(f'Product with id {product_id} not found.')

    from apps.inventory.models import Inventory
    inventory_records = Inventory.objects.filter(product=product).select_related('warehouse')
    inventory_by_warehouse = [
        {
            'warehouse_id': inv.warehouse.id,
            'warehouse_name': inv.warehouse.name,
            'quantity_available': inv.quantity_available,
            'quantity_reserved': inv.quantity_reserved,
        }
        for inv in inventory_records
    ]

    result = {
        'id': product.id,
        'sku': product.sku,
        'name': product.name,
        'description': product.description,
        'category': product.category_id,
        'category_name': product.category.name,
        'unit_price': str(product.unit_price),
        'unit_of_measure': product.unit_of_measure,
        'reorder_level': product.reorder_level,
        'is_active': product.is_active,
        'created_at': product.created_at,
        'updated_at': product.updated_at,
        'inventory_by_warehouse': inventory_by_warehouse,
    }
    cache.set(cache_key, result, PRODUCT_CACHE_TTL)
    return result


def update_product(product_id: int, data: dict) -> Product:
    """Update product details."""
    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        raise ResourceNotFoundException(f'Product with id {product_id} not found.')

    for field, value in data.items():
        setattr(product, field, value)
    product.save()

    # Invalidate caches
    cache.delete(PRODUCT_DETAIL_KEY.replace('{product_id}', str(product_id)))
    cache.delete(PRODUCT_LIST_KEY)
    return product


def delete_product(product_id: int) -> None:
    """Soft-delete a product."""
    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        raise ResourceNotFoundException(f'Product with id {product_id} not found.')
    product.soft_delete()
    cache.delete(PRODUCT_DETAIL_KEY.replace('{product_id}', str(product_id)))
    cache.delete(PRODUCT_LIST_KEY)
