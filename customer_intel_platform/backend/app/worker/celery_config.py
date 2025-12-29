from kombu import Exchange, Queue
from app.core.config import settings

# 1. Broker & Transport Optimization
broker_url = settings.CELERY_BROKER_URL
result_backend = settings.CELERY_RESULT_BACKEND

# Compression (Crucial for large text feedback)
task_compression = 'gzip' 
result_compression = 'gzip'

# 2. Priority Queues Definition
task_queues = (
    # High Priority: Dedicated workers for Enterprise
    Queue("high_priority", Exchange("high_priority"), routing_key="high_priority"),
    # Default: Standard traffic
    Queue("default", Exchange("default"), routing_key="default"),
    # DLQ
    Queue("dead_letter", Exchange("dlx"), routing_key="dlx"),
)

# Defaults
task_default_queue = "default"
task_default_exchange = "default"
task_default_routing_key = "default"

# 3. Worker Limits
worker_prefetch_multiplier = 1
task_acks_late = True
task_reject_on_worker_lost = True

# 4. Route DLQ
task_routes = {
    'app.worker.tasks.*': {'queue': 'default'}, # Default fallback
}