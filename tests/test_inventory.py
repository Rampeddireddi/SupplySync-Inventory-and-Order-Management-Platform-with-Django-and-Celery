"""Tests for inventory management."""
import pytest


@pytest.mark.django_db
class TestInventoryAdjust:
    def test_inbound_adjustment(self, wm_client, product, warehouse, admin_user):
        # First create inventory
        from apps.inventory.models import Inventory
        inv = Inventory.objects.create(
            product=product, warehouse=warehouse,
            quantity_available=50, quantity_reserved=0, quantity_damaged=0,
        )
        response = wm_client.post('/api/v1/inventory/adjust/', {
            'product_id': product.id,
            'warehouse_id': warehouse.id,
            'transaction_type': 'INBOUND',
            'quantity': 20,
            'notes': 'Test inbound',
        })
        assert response.status_code == 201
        inv.refresh_from_db()
        assert inv.quantity_available == 70

    def test_outbound_insufficient_stock(self, wm_client, product, warehouse):
        from apps.inventory.models import Inventory
        Inventory.objects.create(
            product=product, warehouse=warehouse,
            quantity_available=5, quantity_reserved=0, quantity_damaged=0,
        )
        response = wm_client.post('/api/v1/inventory/adjust/', {
            'product_id': product.id,
            'warehouse_id': warehouse.id,
            'transaction_type': 'OUTBOUND',
            'quantity': 10,
        })
        assert response.status_code == 422
        assert response.json()['error_code'] == 'INSUFFICIENT_INVENTORY'

    def test_damage_report(self, wm_client, product, warehouse):
        from apps.inventory.models import Inventory
        inv = Inventory.objects.create(
            product=product, warehouse=warehouse,
            quantity_available=30, quantity_reserved=0, quantity_damaged=0,
        )
        response = wm_client.post('/api/v1/inventory/adjust/', {
            'product_id': product.id,
            'warehouse_id': warehouse.id,
            'transaction_type': 'DAMAGE_REPORT',
            'quantity': 5,
        })
        assert response.status_code == 201
        inv.refresh_from_db()
        assert inv.quantity_available == 25
        assert inv.quantity_damaged == 5


@pytest.mark.django_db
class TestInventoryTransfer:
    def test_transfer_success(self, wm_client, product, warehouse, db):
        from apps.warehouses.models import Warehouse
        from apps.inventory.models import Inventory

        dest = Warehouse.objects.create(
            warehouse_code='WHDEST1',
            name='Destination WH',
            location='Loc',
            city='Pune',
            state='Maharashtra',
            pincode='411001',
            capacity=500,
        )
        Inventory.objects.create(
            product=product, warehouse=warehouse,
            quantity_available=100, quantity_reserved=0, quantity_damaged=0,
        )
        response = wm_client.post('/api/v1/inventory/transfer/', {
            'product_id': product.id,
            'source_warehouse_id': warehouse.id,
            'destination_warehouse_id': dest.id,
            'quantity': 30,
        })
        assert response.status_code == 201
        data = response.json()
        assert 'reference_id' in data
        assert data['reference_id'].startswith('TRANSFER-')


@pytest.mark.django_db
class TestLowStockAlerts:
    def test_low_stock_endpoint(self, admin_client, product, warehouse):
        from apps.inventory.models import Inventory
        # quantity below reorder_level (10)
        Inventory.objects.create(
            product=product, warehouse=warehouse,
            quantity_available=5, quantity_reserved=0, quantity_damaged=0,
        )
        response = admin_client.get('/api/v1/inventory/low-stock/')
        assert response.status_code == 200
        data = response.json()
        assert data['count'] >= 1
