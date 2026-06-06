"""
Cache TTL constants and other shared constants for SupplySync.
All cache timeouts must be defined here, not hardcoded inline.
"""

# Cache TTLs (in seconds)
PRODUCT_CACHE_TTL = 600          # 10 minutes
PRODUCT_LIST_CACHE_TTL = 600     # 10 minutes
CATEGORY_TREE_CACHE_TTL = 1800   # 30 minutes
WAREHOUSE_CACHE_TTL = 900        # 15 minutes
WAREHOUSE_LIST_CACHE_TTL = 900   # 15 minutes
LOW_STOCK_CACHE_TTL = 300        # 5 minutes
SUPPLIER_CACHE_TTL = 1200        # 20 minutes
DASHBOARD_CACHE_TTL = 600        # 10 minutes

# Cache key patterns
PRODUCT_DETAIL_KEY = 'products:detail:{product_id}'
PRODUCT_LIST_KEY = 'products:list'
CATEGORY_TREE_KEY = 'categories:tree'
WAREHOUSE_DETAIL_KEY = 'warehouses:detail:{warehouse_id}'
WAREHOUSE_LIST_KEY = 'warehouses:list'
LOW_STOCK_KEY = 'inventory:low-stock'
SUPPLIER_DETAIL_KEY = 'suppliers:detail:{supplier_id}'
DASHBOARD_KEY = 'reports:dashboard'

# Rate limiting
LOGIN_RATE_LIMIT_KEY = 'rate-limit:login:{ip}'
LOGIN_MAX_ATTEMPTS = 5
LOGIN_RATE_LIMIT_TTL = 900       # 15 minutes

# PO Sequence
PO_SEQUENCE_KEY = 'po-sequence:{date}'
PO_SEQUENCE_TTL = 86400          # 24 hours
