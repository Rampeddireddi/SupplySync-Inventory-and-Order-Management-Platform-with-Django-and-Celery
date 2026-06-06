"""Category model with self-referencing parent-child relationship."""
from django.db import models
from core.models import BaseModel


class Category(BaseModel):
    """Product category with optional parent for nested categories."""
    category_code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    parent_category = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='children',
    )

    class Meta:
        db_table = 'categories'
        verbose_name_plural = 'categories'

    def __str__(self):
        return f'{self.name} ({self.category_code})'
