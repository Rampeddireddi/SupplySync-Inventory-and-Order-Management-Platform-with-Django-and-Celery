"""Inventory models."""
from django.db import models
from django.conf import settings

from core.models import BaseModel
from apps.products.models import Product
from apps.warehouses.models import Warehouse


class Inventory(models.Model):
    """Tracks current stock levels for a product at a warehouse."""
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='inventory_records')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='inventory_records')
    quantity_available = models.IntegerField(default=0)
    quantity_reserved = models.IntegerField(default=0)
    quantity_damaged = models.IntegerField(default=0)
    last_updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        db_table = 'inventory'
        unique_together = [('product', 'warehouse')]

    def __str__(self):
        return f'{self.product.sku} @ {self.warehouse.warehouse_code}: {self.quantity_available}'


class TransactionType(models.TextChoices):
    INBOUND = 'INBOUND', 'Inbound'
    OUTBOUND = 'OUTBOUND', 'Outbound'
    ADJUSTMENT = 'ADJUSTMENT', 'Adjustment'
    TRANSFER = 'TRANSFER', 'Transfer'
    DAMAGE_REPORT = 'DAMAGE_REPORT', 'Damage Report'


class InventoryTransaction(models.Model):
    """
    Append-only audit log of all inventory changes.
    Never soft-delete or update records in this table.
    """
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='transactions')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='transactions')
    transaction_type = models.CharField(max_length=30, choices=TransactionType.choices)
    quantity = models.IntegerField()
    reference_id = models.CharField(max_length=100, null=True, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='inventory_transactions',
    )
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'inventory_transactions'

    def __str__(self):
        return f'{self.transaction_type} {self.quantity} x {self.product.sku} @ {self.warehouse.warehouse_code}'
