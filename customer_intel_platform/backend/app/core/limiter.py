from slowapi import Limiter
from slowapi.util import get_remote_address
from app.core.config import settings

# In Phase 2, we will switch storage_uri to Redis. 
# For Phase 1, Memory is sufficient for a single instance.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/minute"], # Default safety net
    storage_uri="memory://" 
)