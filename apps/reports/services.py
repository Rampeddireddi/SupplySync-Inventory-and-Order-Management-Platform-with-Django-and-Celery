"""
Reports business logic - analytics and aggregations.
"""
import logging
from datetime import timedelta

from django.core.cache import cache
from django.db.models import Sum, Count, F, ExpressionWrapper, DecimalField
from django.utils import timezone

from core.constants import DASHBOARD_CACHE_TTL, DASHBOARD_KEY

logger = logging.getLogger(__name__)


def get_dashboard_summary() -> dict:
    """
    Aggregate dashboard metrics. Cached in Redis for 10 minutes.
    """
    cached = cache.get(DASHBOARD_KEY)
    if cached:
        return cached

    from apps.warehouses.models import Warehouse
    from apps.products.models import Product
    from apps.suppliers.models import Supplier
    from apps.inventory.models import Inventory, InventoryTransaction, TransactionType
    from apps.purchase_orders.models import PurchaseOrder, PurchaseOrderStatus
    from apps.sales_orders.models import SalesOrder, SalesOrderStatus

    total_warehouses = Warehouse.objects.filter(is_active=True).count()
    total_products = Product.objects.filter(is_active=True).count()
    total_suppliers = Supplier.objects.filter(is_active=True).count()

    # Total inventory value: SUM(quantity_available * unit_price)
    inv_value_qs = Inventory.objects.filter(
        is_deleted=False,
        product__is_active=True,
    ).annotate(
        line_value=ExpressionWrapper(
            F('quantity_available') * F('product__unit_price'),
            output_field=DecimalField(max_digits=20, decimal_places=2),
        )
    ).aggregate(total=Sum('line_value'))
    total_inventory_value = inv_value_qs['total'] or 0

    # Open POs: not RECEIVED or CANCELLED
    open_po_statuses = [
        PurchaseOrderStatus.DRAFT,
        PurchaseOrderStatus.PENDING_APPROVAL,
        PurchaseOrderStatus.APPROVED,
        PurchaseOrderStatus.ORDERED,
        PurchaseOrderStatus.PARTIALLY_RECEIVED,
    ]
    open_purchase_orders = PurchaseOrder.objects.filter(status__in=open_po_statuses).count()

    # Pending sales orders
    pending_sales_orders = SalesOrder.objects.filter(
        status__in=[SalesOrderStatus.PENDING, SalesOrderStatus.CONFIRMED, SalesOrderStatus.PROCESSING]
    ).count()

    # Low stock count
    from apps.inventory.services import get_low_stock_alerts
    low_stock_items = get_low_stock_alerts()
    low_stock_product_count = len(low_stock_items)

    # Top 5 selling products in last 30 days (by OUTBOUND transactions)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    top_selling = (
        InventoryTransaction.objects
        .filter(
            transaction_type=TransactionType.OUTBOUND,
            created_at__gte=thirty_days_ago,
        )
        .values('product_id')
        .annotate(total_dispatched=Sum('quantity'))
        .order_by('-total_dispatched')[:5]
    )
    top_selling_products = list(top_selling)

    # Last 10 transactions
    recent_txns = InventoryTransaction.objects.select_related(
        'product', 'warehouse', 'performed_by'
    ).order_by('-created_at')[:10]
    recent_transactions = [
        {
            'id': tx.id,
            'product_id': tx.product_id,
            'product_sku': tx.product.sku,
            'warehouse_id': tx.warehouse_id,
            'warehouse_name': tx.warehouse.name,
            'transaction_type': tx.transaction_type,
            'quantity': tx.quantity,
            'created_at': tx.created_at.isoformat(),
        }
        for tx in recent_txns
    ]

    result = {
        'total_warehouses': total_warehouses,
        'total_products': total_products,
        'total_suppliers': total_suppliers,
        'total_inventory_value': str(round(total_inventory_value, 2)),
        'open_purchase_orders': open_purchase_orders,
        'pending_sales_orders': pending_sales_orders,
        'low_stock_product_count': low_stock_product_count,
        'top_selling_products': top_selling_products,
        'recent_transactions': recent_transactions,
    }

    cache.set(DASHBOARD_KEY, result, DASHBOARD_CACHE_TTL)
    return result


def get_inventory_valuation(warehouse_id: int = None) -> dict:
    """Return inventory valuation grouped by warehouse."""
    from apps.inventory.models import Inventory
    from apps.warehouses.models import Warehouse

    qs = Inventory.objects.filter(
        is_deleted=False,
        product__is_active=True,
    ).select_related('product', 'warehouse')

    if warehouse_id:
        qs = qs.filter(warehouse_id=warehouse_id)

    # Group by warehouse
    warehouse_map = {}
    grand_total = 0

    for inv in qs:
        wh_id = inv.warehouse.id
        if wh_id not in warehouse_map:
            warehouse_map[wh_id] = {
                'warehouse_id': wh_id,
                'warehouse_name': inv.warehouse.name,
                'products': [],
                'warehouse_total_value': 0,
            }

        total_value = float(inv.product.unit_price) * inv.quantity_available
        warehouse_map[wh_id]['products'].append({
            'sku': inv.product.sku,
            'product_name': inv.product.name,
            'quantity_available': inv.quantity_available,
            'unit_price': str(inv.product.unit_price),
            'total_value': round(total_value, 2),
        })
        warehouse_map[wh_id]['warehouse_total_value'] += total_value
        grand_total += total_value

    for wh in warehouse_map.values():
        wh['warehouse_total_value'] = round(wh['warehouse_total_value'], 2)

    return {
        'warehouses': list(warehouse_map.values()),
        'grand_total_value': round(grand_total, 2),
    }


def get_purchase_order_summary(
    start_date=None, end_date=None, supplier_id=None, status=None
) -> dict:
    """Return purchase order summary with breakdown by status and top suppliers."""
    from apps.purchase_orders.models import PurchaseOrder, PurchaseOrderStatus

    qs = PurchaseOrder.objects.all()
    if start_date:
        qs = qs.filter(created_at__date__gte=start_date)
    if end_date:
        qs = qs.filter(created_at__date__lte=end_date)
    if supplier_id:
        qs = qs.filter(supplier_id=supplier_id)
    if status:
        qs = qs.filter(status=status)

    total_orders = qs.count()
    total_value = qs.aggregate(total=Sum('total_amount'))['total'] or 0

    breakdown_by_status = list(
        qs.values('status').annotate(
            count=Count('id'),
            total_value=Sum('total_amount'),
        )
    )

    top_suppliers = list(
        qs.values('supplier_id', 'supplier__name')
        .annotate(total_value=Sum('total_amount'))
        .order_by('-total_value')[:5]
        .values('supplier_id', supplier_name=F('supplier__name'), total_value=Sum('total_amount'))
    )

    return {
        'total_orders': total_orders,
        'total_value': str(round(total_value, 2)),
        'breakdown_by_status': breakdown_by_status,
        'top_suppliers': top_suppliers,
    }


def get_sales_order_summary(
    start_date=None, end_date=None, warehouse_id=None, status=None
) -> dict:
    """Return sales order summary with breakdown by status and top products."""
    from apps.sales_orders.models import SalesOrder, SalesOrderItem, SalesOrderStatus

    qs = SalesOrder.objects.all()
    if start_date:
        qs = qs.filter(created_at__date__gte=start_date)
    if end_date:
        qs = qs.filter(created_at__date__lte=end_date)
    if warehouse_id:
        qs = qs.filter(warehouse_id=warehouse_id)
    if status:
        qs = qs.filter(status=status)

    total_orders = qs.count()

    delivered_qs = qs.filter(status=SalesOrderStatus.DELIVERED)
    total_revenue = delivered_qs.aggregate(total=Sum('total_amount'))['total'] or 0
    delivered_count = delivered_qs.count()
    avg_order_value = (total_revenue / delivered_count) if delivered_count > 0 else 0

    breakdown_by_status = list(
        qs.values('status').annotate(
            count=Count('id'),
            total_value=Sum('total_amount'),
        )
    )

    # Top 5 products by revenue from SalesOrderItem
    so_ids = list(qs.values_list('id', flat=True))
    top_products = list(
        SalesOrderItem.objects.filter(sales_order_id__in=so_ids)
        .values('product_id', 'product__name', 'product__sku')
        .annotate(total_revenue=Sum('total_price'))
        .order_by('-total_revenue')[:5]
    )

    return {
        'total_orders': total_orders,
        'total_revenue': str(round(total_revenue, 2)),
        'average_order_value': str(round(avg_order_value, 2)),
        'breakdown_by_status': breakdown_by_status,
        'top_products_by_revenue': top_products,
    }
