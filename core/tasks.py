"""Shared Celery tasks for SupplySync core."""
from celery import shared_task
import logging

logger = logging.getLogger(__name__)
