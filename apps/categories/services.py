"""Category business logic."""
import logging
from django.core.cache import cache

from core.utils import generate_category_code
from core.exceptions import ResourceNotFoundException, DuplicateResourceException
from core.constants import CATEGORY_TREE_CACHE_TTL, CATEGORY_TREE_KEY

from .models import Category

logger = logging.getLogger(__name__)


def create_category(data: dict) -> Category:
    """Create a new category. Auto-generates category_code if not provided."""
    cache.delete(CATEGORY_TREE_KEY)

    if not data.get('category_code'):
        while True:
            code = generate_category_code()
            if not Category.all_objects.filter(category_code=code).exists():
                data['category_code'] = code
                break
    else:
        if Category.all_objects.filter(category_code=data['category_code']).exists():
            raise DuplicateResourceException(
                f"Category with code '{data['category_code']}' already exists."
            )

    category = Category.objects.create(**data)
    logger.info("Category created: %s", category.category_code)
    return category


def get_category_tree() -> list:
    """Return the full category hierarchy as a nested tree. Cached in Redis."""
    cached = cache.get(CATEGORY_TREE_KEY)
    if cached is not None:
        return cached

    from .serializers import CategoryTreeSerializer
    root_categories = Category.objects.filter(parent_category__isnull=True)
    serializer = CategoryTreeSerializer(root_categories, many=True)
    result = serializer.data
    cache.set(CATEGORY_TREE_KEY, result, CATEGORY_TREE_CACHE_TTL)
    return result


def update_category(category_id: int, data: dict) -> Category:
    """Update a category."""
    try:
        category = Category.objects.get(pk=category_id)
    except Category.DoesNotExist:
        raise ResourceNotFoundException(f'Category with id {category_id} not found.')

    for field, value in data.items():
        setattr(category, field, value)
    category.save()
    cache.delete(CATEGORY_TREE_KEY)
    return category


def delete_category(category_id: int) -> None:
    """Soft-delete a category."""
    try:
        category = Category.objects.get(pk=category_id)
    except Category.DoesNotExist:
        raise ResourceNotFoundException(f'Category with id {category_id} not found.')
    category.soft_delete()
    cache.delete(CATEGORY_TREE_KEY)
