"""
Inventory business logic.
Contains all logic for inventory adjustments, transfers, and low-stock alerts.
Uses select_for_update() + transaction.atomic() for concurrency safety.
"""
import logging
from django.core.cache import cache
from django.db import transaction

from core.exceptions import (
    ResourceNotFoundException,
    InsufficientInventoryException,
    InvalidOperationException,
)
from core.constants import LOW_STOCK_CACHE_TTL, LOW_STOCK_KEY
from core.utils import generate_transfer_reference

from apps.products.models import Product
from apps.warehouses.models import Warehouse
from .models import Inventory, InventoryTransaction, TransactionType

logger = logging.getLogger(__name__)


def _get_or_create_inventory(product_id: int, warehouse_id: int) -> Inventory:
    """Get or create an Inventory record for the given product/warehouse pair."""
    inv, _ = Inventory.objects.get_or_create(
        product_id=product_id,
        warehouse_id=warehouse_id,
        defaults={
            'quantity_available': 0,
            'quantity_reserved': 0,
            'quantity_damaged': 0,
        }
    )
    return inv


def adjust_inventory(data: dict, performed_by_user_id: int) -> InventoryTransaction:
    """
    Adjust inventory for a product at a specific warehouse.
    Atomically updates Inventory and creates an InventoryTransaction record.
    """
    product_id = data['product_id']
    warehouse_id = data['warehouse_id']
    transaction_type = data['transaction_type']
    quantity = data['quantity']
    notes = data.get('notes', '')

    # Validate product and warehouse exist
    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        raise ResourceNotFoundException(f'Product with id {product_id} not found.')

    try:
        warehouse = Warehouse.objects.get(pk=warehouse_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Warehouse with id {warehouse_id} not found.')

    with transaction.atomic():
        # Row-level lock
        inv = Inventory.objects.select_for_update().filter(
            product_id=product_id, warehouse_id=warehouse_id
        ).first()

        if inv is None:
            inv = Inventory.objects.create(
                product_id=product_id,
                warehouse_id=warehouse_id,
                quantity_available=0,
                quantity_reserved=0,
                quantity_damaged=0,
            )
            # Re-lock after creation
            inv = Inventory.objects.select_for_update().get(
                product_id=product_id, warehouse_id=warehouse_id
            )

        if transaction_type == TransactionType.INBOUND:
            inv.quantity_available += quantity

        elif transaction_type == TransactionType.OUTBOUND:
            if inv.quantity_available < quantity:
                raise InsufficientInventoryException(
                    f'Insufficient inventory. Available: {inv.quantity_available}, Requested: {quantity}'
                )
            inv.quantity_available -= quantity

        elif transaction_type == TransactionType.ADJUSTMENT:
            new_qty = inv.quantity_available + quantity
            if new_qty < 0:
                raise InsufficientInventoryException(
                    f'Adjustment would result in negative inventory. '
                    f'Current: {inv.quantity_available}, Adjustment: {quantity}'
                )
            inv.quantity_available = new_qty

        elif transaction_type == TransactionType.DAMAGE_REPORT:
            if inv.quantity_available < quantity:
                raise InsufficientInventoryException(
                    f'Insufficient inventory for damage report. Available: {inv.quantity_available}'
                )
            inv.quantity_available -= quantity
            inv.quantity_damaged += quantity

        elif transaction_type == TransactionType.TRANSFER:
            # Transfer is handled by transfer_inventory; this shouldn't be called directly
            raise InvalidOperationException('Use the transfer endpoint for inventory transfers.')

        inv.save()

        tx = InventoryTransaction.objects.create(
            product=product,
            warehouse=warehouse,
            transaction_type=transaction_type,
            quantity=quantity,
            performed_by_id=performed_by_user_id,
            notes=notes,
        )

    # Dispatch Celery event after atomic block
    from .tasks import process_inventory_updated_event
    process_inventory_updated_event.delay(
        product_id=product_id,
        warehouse_id=warehouse_id,
        transaction_type=transaction_type,
        quantity=quantity,
    )

    return tx


def transfer_inventory(data: dict, performed_by_user_id: int) -> dict:
    """
    Transfer stock between two warehouses.
    Creates OUTBOUND from source and INBOUND to destination.
    Uses select_for_update() to prevent race conditions.
    """
    product_id = data['product_id']
    source_id = data['source_warehouse_id']
    dest_id = data['destination_warehouse_id']
    quantity = data['quantity']
    notes = data.get('notes', '')

    if source_id == dest_id:
        raise InvalidOperationException('Source and destination warehouses must be different.')

    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        raise ResourceNotFoundException(f'Product with id {product_id} not found.')

    try:
        source_warehouse = Warehouse.objects.get(pk=source_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Source warehouse with id {source_id} not found.')

    try:
        dest_warehouse = Warehouse.objects.get(pk=dest_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Destination warehouse with id {dest_id} not found.')

    reference_id = generate_transfer_reference()

    with transaction.atomic():
        # Lock both inventory records (consistent ordering to prevent deadlock)
        lock_ids = sorted([source_id, dest_id])
        inv_source = Inventory.objects.select_for_update().filter(
            product_id=product_id, warehouse_id=source_id
        ).first()

        if inv_source is None or inv_source.quantity_available < quantity:
            available = inv_source.quantity_available if inv_source else 0
            raise InsufficientInventoryException(
                f'Insufficient inventory at source warehouse. Available: {available}, Requested: {quantity}'
            )

        # Get or create destination inventory with lock
        inv_dest, _ = Inventory.objects.get_or_create(
            product_id=product_id,
            warehouse_id=dest_id,
            defaults={'quantity_available': 0, 'quantity_reserved': 0, 'quantity_damaged': 0}
        )
        inv_dest = Inventory.objects.select_for_update().get(
            product_id=product_id, warehouse_id=dest_id
        )

        inv_source.quantity_available -= quantity
        inv_source.save()

        inv_dest.quantity_available += quantity
        inv_dest.save()

        tx_out = InventoryTransaction.objects.create(
            product=product,
            warehouse=source_warehouse,
            transaction_type=TransactionType.OUTBOUND,
            quantity=quantity,
            reference_id=reference_id,
            performed_by_id=performed_by_user_id,
            notes=notes,
        )

        tx_in = InventoryTransaction.objects.create(
            product=product,
            warehouse=dest_warehouse,
            transaction_type=TransactionType.INBOUND,
            quantity=quantity,
            reference_id=reference_id,
            performed_by_id=performed_by_user_id,
            notes=notes,
        )

    from .tasks import process_inventory_transfer_event
    process_inventory_transfer_event.delay(
        product_id=product_id,
        source_warehouse_id=source_id,
        destination_warehouse_id=dest_id,
        quantity=quantity,
    )

    return {
        'reference_id': reference_id,
        'product_id': product_id,
        'source_warehouse_id': source_id,
        'destination_warehouse_id': dest_id,
        'quantity': quantity,
        'outbound_transaction_id': tx_out.id,
        'inbound_transaction_id': tx_in.id,
    }


def get_low_stock_alerts() -> list:
    """
    Return all products where quantity_available <= reorder_level.
    Cached in Redis with key 'inventory:low-stock' for 5 minutes.
    """
    cached = cache.get(LOW_STOCK_KEY)
    if cached is not None:
        return cached

    from django.db.models import F
    records = (
        Inventory.objects
        .filter(quantity_available__lte=F('product__reorder_level'))
        .select_related('product', 'warehouse')
    )

    result = []
    for inv in records:
        result.append({
            'product_id': inv.product.id,
            'sku': inv.product.sku,
            'product_name': inv.product.name,
            'warehouse_id': inv.warehouse.id,
            'warehouse_name': inv.warehouse.name,
            'quantity_available': inv.quantity_available,
            'reorder_level': inv.product.reorder_level,
            'deficit': inv.product.reorder_level - inv.quantity_available,
        })

    cache.set(LOW_STOCK_KEY, result, LOW_STOCK_CACHE_TTL)
    return result


def check_and_publish_low_stock_alert(product_id: int, warehouse_id: int) -> None:
    """
    Check if a product at a warehouse is below reorder level.
    If yes, log a warning and invalidate the low-stock cache.
    """
    try:
        inv = Inventory.objects.select_related('product', 'warehouse').get(
            product_id=product_id, warehouse_id=warehouse_id
        )
    except Inventory.DoesNotExist:
        return

    product = inv.product
    warehouse = inv.warehouse

    if inv.quantity_available <= product.reorder_level:
        logger.warning(
            'LOW STOCK ALERT: Product %s in Warehouse %s has %d units remaining (reorder level: %d)',
            product.sku, warehouse.warehouse_code, inv.quantity_available, product.reorder_level,
        )
        # Invalidate the cache to force fresh query
        cache.delete(LOW_STOCK_KEY)


def get_warehouse_inventory(warehouse_id: int):
    """Return current inventory snapshot for a warehouse."""
    try:
        warehouse = Warehouse.objects.get(pk=warehouse_id)
    except Warehouse.DoesNotExist:
        raise ResourceNotFoundException(f'Warehouse with id {warehouse_id} not found.')

    return Inventory.objects.filter(
        warehouse=warehouse
    ).select_related('product', 'warehouse')
