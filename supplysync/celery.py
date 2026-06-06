import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'supplysync.settings.development')

app = Celery('supplysync')

app.config_from_object('django.conf:settings', namespace='CELERY')

app.autodiscover_tasks([
    'apps.accounts',
    'apps.warehouses',
    'apps.categories',
    'apps.products',
    'apps.inventory',
    'apps.suppliers',
    'apps.purchase_orders',
    'apps.sales_orders',
    'apps.reports',
    'core',
])

app.conf.task_serializer = 'json'
app.conf.result_serializer = 'json'
app.conf.accept_content = ['json']
app.conf.timezone = 'Asia/Kolkata'
