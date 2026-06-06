"""
Purchase order business logic.
"""
import logging
from datetime import date, datetime

from django.core.cache import cache
from django.db import transaction

from core.exceptions import (
    ResourceNotFoundException,
    InvalidOperationException,
)
from core.constants import PO_SEQUENCE_KEY, PO_SEQUENCE_TTL

from apps.suppliers.models import Supplier
from apps.warehouses.models import Warehouse
from apps.products.models import Product
from .models import PurchaseOrder, PurchaseOrderItem, PurchaseOrderStatus

logger = logging.getLogger(__name__)


def _generate_po_number() -> str:
    """
    Generate a PO number in format PO-<YYYYMMDD>-<4-digit zero-padded daily sequence>.
    Uses Redis INCR for atomic daily sequence maintenance.
    """
    today_str = date.today().strftime('%Y%m%d')
    redis_key = PO_SEQUENCE_KEY.replace('{date}', today_str)

    # Try to increment; if key doesn't exist, create with value 1 and set TTL
    try:
        seq = cache.incr(redis_key)
    except ValueError:
        # Key doesn't exist in cache
        cache.set(redis_key, 1, PO_SEQUENCE_TTL)
        seq = 1

    return f'PO-{today_str}-{str(seq).zfill(4)}'


def create_purchase_order(data: dict, created_by_user_id: int) -> PurchaseOrder:
    """Create a new purchase order in DRAFT status."""
    po_number = _generate_po_number()
    items_data = data.pop('items', [])

    po = PurchaseOrder.objects.create(
        po_number=po_number,
        supplier_id=data['supplier'],
        warehouse_id=data['warehouse'],
        status=PurchaseOrderStatus.DRAFT,
        expected_delivery_date=data.get('expected_delivery_date'),
        notes=data.get('notes'),
        created_by_id=created_by_user_id,
        total_amount=0,
    )

    # Create items if provided
    total = 0
    for item in items_data:
        total_price = item['quantity_ordered'] * item['unit_price']
        PurchaseOrderItem.objects.create(
            purchase_order=po,
            product_id=item['product'],
            quantity_ordered=item['quantity_ordered'],
            unit_price=item['unit_price'],
            total_price=total_price,
        )
        total += total_price

    if total > 0:
        po.total_amount = total
        po.save(update_fields=['total_amount'])

    logger.info("Purchase Order created: %s", po.po_number)
    return po


def submit_purchase_order(po_id: int) -> PurchaseOrder:
    """Move PO from DRAFT to PENDING_APPROVAL."""
    try:
        po = PurchaseOrder.objects.get(pk=po_id)
    except PurchaseOrder.DoesNotExist:
        raise ResourceNotFoundException(f'Purchase Order with id {po_id} not found.')

    if po.status != PurchaseOrderStatus.DRAFT:
        raise InvalidOperationException(
            f'Only DRAFT purchase orders can be submitted. Current status: {po.status}'
        )

    if not po.items.exists():
        raise InvalidOperationException('PO_HAS_NO_ITEMS')

    po.status = PurchaseOrderStatus.PENDING_APPROVAL
    po.save(update_fields=['status'])
    return po


def approve_purchase_order(po_id: int, approved_by_user_id: int) -> PurchaseOrder:
    """Move PO from PENDING_APPROVAL to APPROVED."""
    try:
        po = PurchaseOrder.objects.get(pk=po_id)
    except PurchaseOrder.DoesNotExist:
        raise ResourceNotFoundException(f'Purchase Order with id {po_id} not found.')

    if po.status != PurchaseOrderStatus.PENDING_APPROVAL:
        raise InvalidOperationException(
            f'Only PENDING_APPROVAL purchase orders can be approved. Current status: {po.status}'
        )

    if po.created_by_id == approved_by_user_id:
        from rest_framework.exceptions import PermissionDenied
        class SelfApprovalException(PermissionDenied):
            default_code = 'SELF_APPROVAL_NOT_ALLOWED'
            default_detail = 'A purchase order cannot be approved by the same user who created it.'
        raise SelfApprovalException()

    po.status = PurchaseOrderStatus.APPROVED
    po.approved_by_id = approved_by_user_id
    po.save(update_fields=['status', 'approved_by'])
    return po


def receive_purchase_order(po_id: int, data: dict, performed_by_user_id: int) -> PurchaseOrder:
    """Record receipt of goods against a purchase order."""
    try:
        po = PurchaseOrder.objects.select_related('warehouse').get(pk=po_id)
    except PurchaseOrder.DoesNotExist:
        raise ResourceNotFoundException(f'Purchase Order with id {po_id} not found.')

    if po.status not in [
        PurchaseOrderStatus.APPROVED,
        PurchaseOrderStatus.ORDERED,
        PurchaseOrderStatus.PARTIALLY_RECEIVED,
    ]:
        raise InvalidOperationException(
            f'Purchase order cannot be received in current status: {po.status}'
        )

    items_data = data.get('items', [])
    actual_delivery_date = data.get('actual_delivery_date')

    with transaction.atomic():
        for item_data in items_data:
            po_item_id = item_data['po_item_id']
            qty_received = item_data['quantity_received']

            try:
                po_item = PurchaseOrderItem.objects.get(pk=po_item_id, purchase_order=po)
            except PurchaseOrderItem.DoesNotExist:
                raise ResourceNotFoundException(f'PO Item with id {po_item_id} not found.')

            remaining = po_item.quantity_ordered - po_item.quantity_received
            if qty_received > remaining:
                raise InvalidOperationException(
                    f'Cannot receive {qty_received} units for item {po_item_id}. '
                    f'Only {remaining} units remaining.'
                )

            po_item.quantity_received += qty_received
            po_item.save(update_fields=['quantity_received'])

            # Create INBOUND inventory adjustment
            from apps.inventory.services import adjust_inventory
            adjust_inventory(
                data={
                    'product_id': po_item.product_id,
                    'warehouse_id': po.warehouse_id,
                    'transaction_type': 'INBOUND',
                    'quantity': qty_received,
                    'notes': f'Received against PO {po.po_number}',
                },
                performed_by_user_id=performed_by_user_id,
            )

        # Determine new PO status
        all_items = po.items.all()
        all_received = all(
            item.quantity_received >= item.quantity_ordered
            for item in all_items
        )
        any_received = any(item.quantity_received > 0 for item in all_items)

        if all_received:
            po.status = PurchaseOrderStatus.RECEIVED
        elif any_received:
            po.status = PurchaseOrderStatus.PARTIALLY_RECEIVED

        if actual_delivery_date:
            po.actual_delivery_date = actual_delivery_date

        po.save(update_fields=['status', 'actual_delivery_date'])

    # Dispatch Celery event
    from .tasks import process_purchase_order_received_event
    process_purchase_order_received_event.delay(
        po_id=po_id,
        received_by_user_id=performed_by_user_id,
    )

    return po


def cancel_purchase_order(po_id: int, reason: str) -> PurchaseOrder:
    """Cancel a purchase order."""
    try:
        po = PurchaseOrder.objects.get(pk=po_id)
    except PurchaseOrder.DoesNotExist:
        raise ResourceNotFoundException(f'Purchase Order with id {po_id} not found.')

    cancellable_statuses = [
        PurchaseOrderStatus.DRAFT,
        PurchaseOrderStatus.PENDING_APPROVAL,
        PurchaseOrderStatus.APPROVED,
    ]

    if po.status not in cancellable_statuses:
        raise InvalidOperationException('PO_CANCELLATION_NOT_ALLOWED')

    po.status = PurchaseOrderStatus.CANCELLED
    if reason:
        po.notes = f'{po.notes}\nCancellation reason: {reason}' if po.notes else f'Cancellation reason: {reason}'
    po.save(update_fields=['status', 'notes'])
    return po
