"""Category URL patterns."""
from django.urls import path
from .views import CategoryListCreateView, CategoryTreeView, CategoryDetailView

urlpatterns = [
    path('', CategoryListCreateView.as_view(), name='category-list-create'),
    path('tree/', CategoryTreeView.as_view(), name='category-tree'),
    path('<int:pk>/', CategoryDetailView.as_view(), name='category-detail'),
]
