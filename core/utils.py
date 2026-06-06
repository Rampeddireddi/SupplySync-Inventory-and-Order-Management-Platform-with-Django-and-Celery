"""
Shared utility functions for SupplySync.
"""
import random
import string
import uuid


def generate_random_alphanumeric(length: int) -> str:
    """Generate a random uppercase alphanumeric string of given length."""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=length))


def generate_warehouse_code() -> str:
    """Generate a warehouse code in format WH<6-char alphanumeric>."""
    return f'WH{generate_random_alphanumeric(6)}'


def generate_category_code() -> str:
    """Generate a category code in format CAT-<6-char alphanumeric>."""
    return f'CAT-{generate_random_alphanumeric(6)}'


def generate_product_sku(category_code: str) -> str:
    """Generate a product SKU in format SKU-<CATEGORY_CODE>-<8-char alphanumeric>."""
    return f'SKU-{category_code}-{generate_random_alphanumeric(8)}'


def generate_supplier_code() -> str:
    """Generate a supplier code in format SUP-<6-char alphanumeric>."""
    return f'SUP-{generate_random_alphanumeric(6)}'


def generate_transfer_reference() -> str:
    """Generate a transfer reference in format TRANSFER-<uuid4 short>."""
    short_uuid = str(uuid.uuid4()).replace('-', '')[:8].upper()
    return f'TRANSFER-{short_uuid}'
