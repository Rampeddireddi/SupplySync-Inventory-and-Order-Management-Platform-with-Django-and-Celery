"""
Pytest configuration and shared fixtures for SupplySync tests.
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        email='admin@test.com',
        username='admin',
        password='Admin@1234',
        full_name='Test Admin',
        role='ADMIN',
    )


@pytest.fixture
def warehouse_manager(db):
    return User.objects.create_user(
        email='wm@test.com',
        username='warehousemanager',
        password='Admin@1234',
        full_name='Warehouse Manager',
        role='WAREHOUSE_MANAGER',
    )


@pytest.fixture
def procurement_manager(db):
    return User.objects.create_user(
        email='pm@test.com',
        username='procurementmanager',
        password='Admin@1234',
        full_name='Procurement Manager',
        role='PROCUREMENT_MANAGER',
    )


@pytest.fixture
def staff_user(db):
    return User.objects.create_user(
        email='staff@test.com',
        username='staffuser',
        password='Admin@1234',
        full_name='Staff User',
        role='STAFF',
    )


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    refresh = RefreshToken.for_user(admin_user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


@pytest.fixture
def wm_client(warehouse_manager):
    client = APIClient()
    refresh = RefreshToken.for_user(warehouse_manager)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


@pytest.fixture
def pm_client(procurement_manager):
    client = APIClient()
    refresh = RefreshToken.for_user(procurement_manager)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


@pytest.fixture
def staff_client(staff_user):
    client = APIClient()
    refresh = RefreshToken.for_user(staff_user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


@pytest.fixture
def warehouse(db):
    from apps.warehouses.models import Warehouse
    return Warehouse.objects.create(
        warehouse_code='WHTEST1',
        name='Test Warehouse',
        location='Test Location',
        city='Mumbai',
        state='Maharashtra',
        pincode='400001',
        capacity=1000,
        is_active=True,
    )


@pytest.fixture
def category(db):
    from apps.categories.models import Category
    return Category.objects.create(
        category_code='CAT-TEST1',
        name='Test Category',
    )


@pytest.fixture
def product(db, category):
    from apps.products.models import Product
    return Product.objects.create(
        sku='SKU-TEST-12345678',
        name='Test Product',
        category=category,
        unit_price='100.00',
        unit_of_measure='PCS',
        reorder_level=10,
    )


@pytest.fixture
def supplier(db):
    from apps.suppliers.models import Supplier
    return Supplier.objects.create(
        supplier_code='SUP-TEST1',
        name='Test Supplier',
        contact_person='John Doe',
        email='supplier@test.com',
        phone='9999999999',
        address='123 Test Street',
        city='Delhi',
        state='Delhi',
        pincode='110001',
    )


@pytest.fixture
def inventory(db, product, warehouse):
    from apps.inventory.models import Inventory
    return Inventory.objects.create(
        product=product,
        warehouse=warehouse,
        quantity_available=100,
        quantity_reserved=0,
        quantity_damaged=0,
    )
