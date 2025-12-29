from celery import Celery
from app.core.config import settings

celery_app = Celery("customer_intel_worker")

# Load from dedicated config object
celery_app.config_from_object("app.worker.celery_config")

# Auto-discover tasks
celery_app.autodiscover_tasks(["app.worker"])