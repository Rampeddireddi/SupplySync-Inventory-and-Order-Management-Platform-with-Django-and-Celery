"""Tests for order lifecycle (purchase orders and sales orders)."""
import pytest


@pytest.mark.django_db
class TestPurchaseOrderLifecycle:
    def test_create_po(self, pm_client, supplier, warehouse):
        response = pm_client.post('/api/v1/purchase-orders/', {
            'supplier': supplier.id,
            'warehouse': warehouse.id,
            'notes': 'Test PO',
        })
        assert response.status_code == 201
        data = response.json()
        assert data['status'] == 'DRAFT'
        assert data['po_number'].startswith('PO-')

    def test_po_lifecycle(self, pm_client, wm_client, admin_client, supplier, warehouse, product, db):
        # Create PO
        resp = pm_client.post('/api/v1/purchase-orders/', {
            'supplier': supplier.id,
            'warehouse': warehouse.id,
            'items': [{'product': product.id, 'quantity_ordered': 50, 'unit_price': '100.00'}],
        }, format='json')
        assert resp.status_code == 201
        po_id = resp.json()['id']

        # Submit
        resp = pm_client.post(f'/api/v1/purchase-orders/{po_id}/submit/')
        assert resp.status_code == 200
        assert resp.json()['status'] == 'PENDING_APPROVAL'

        # Approve (by admin - different from creator)
        resp = admin_client.post(f'/api/v1/purchase-orders/{po_id}/approve/')
        assert resp.status_code == 200
        assert resp.json()['status'] == 'APPROVED'

    def test_self_approval_not_allowed(self, pm_client, supplier, warehouse, product, db):
        from apps.accounts.models import User

        # Create PO as procurement manager
        resp = pm_client.post('/api/v1/purchase-orders/', {
            'supplier': supplier.id,
            'warehouse': warehouse.id,
            'items': [{'product': product.id, 'quantity_ordered': 10, 'unit_price': '50.00'}],
        }, format='json')
        po_id = resp.json()['id']

        # Submit
        pm_client.post(f'/api/v1/purchase-orders/{po_id}/submit/')

        # Try to approve as the same user (need WAREHOUSE_MANAGER or ADMIN role)
        # PM can't approve anyway - this tests the permission
        resp = pm_client.post(f'/api/v1/purchase-orders/{po_id}/approve/')
        assert resp.status_code == 403  # PM can't approve

    def test_cancel_po(self, pm_client, supplier, warehouse):
        resp = pm_client.post('/api/v1/purchase-orders/', {
            'supplier': supplier.id,
            'warehouse': warehouse.id,
        })
        po_id = resp.json()['id']

        resp = pm_client.post(f'/api/v1/purchase-orders/{po_id}/cancel/', {'reason': 'Test cancel'})
        assert resp.status_code == 200
        assert resp.json()['status'] == 'CANCELLED'


@pytest.mark.django_db
class TestSalesOrderLifecycle:
    def test_create_sales_order_with_sufficient_stock(
        self, staff_client, warehouse, product, db
    ):
        from apps.inventory.models import Inventory
        Inventory.objects.create(
            product=product, warehouse=warehouse,
            quantity_available=50, quantity_reserved=0, quantity_damaged=0,
        )
        response = staff_client.post('/api/v1/sales-orders/', {
            'customer_name': 'Alice',
            'customer_email': 'alice@test.com',
            'customer_phone': '9876543210',
            'shipping_address': '123 Main St',
            'warehouse': warehouse.id,
            'items': [{'product': product.id, 'quantity': 10, 'unit_price': '100.00'}],
        }, format='json')
        assert response.status_code == 201
        assert response.json()['status'] == 'CONFIRMED'

    def test_create_sales_order_insufficient_stock(
        self, staff_client, warehouse, product, db
    ):
        from apps.inventory.models import Inventory
        Inventory.objects.create(
            product=product, warehouse=warehouse,
            quantity_available=5, quantity_reserved=0, quantity_damaged=0,
        )
        response = staff_client.post('/api/v1/sales-orders/', {
            'customer_name': 'Bob',
            'customer_email': 'bob@test.com',
            'customer_phone': '9876543211',
            'shipping_address': '456 Elm St',
            'warehouse': warehouse.id,
            'items': [{'product': product.id, 'quantity': 10, 'unit_price': '100.00'}],
        }, format='json')
        assert response.status_code == 422
        data = response.json()
        assert 'short_items' in data or 'INSUFFICIENT_STOCK' in str(data)
