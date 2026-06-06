"""
Standard pagination for SupplySync API.
"""
from rest_framework.pagination import PageNumberPagination


class StandardResultsPagination(PageNumberPagination):
    """
    Default paginator for all list endpoints.
    Supports ?page_size query parameter up to a max of 100.
    """
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
