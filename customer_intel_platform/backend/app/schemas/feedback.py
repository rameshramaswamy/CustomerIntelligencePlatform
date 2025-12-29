from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from uuid import UUID

class FeedbackCreate(BaseModel):
    source: str
    content: str
    metadata: Optional[dict] = {}

class FeedbackResponse(FeedbackCreate):
    id: UUID
    tenant_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True

class FeedbackBulkCreate(BaseModel):
    items: List[FeedbackCreate]