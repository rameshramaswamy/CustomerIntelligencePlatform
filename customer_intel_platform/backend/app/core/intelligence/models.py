from pydantic import BaseModel, Field, field_validator
from typing import List, Literal

class FeedbackTags(BaseModel):
    category: Literal["Bug", "Feature", "Pricing", "Support", "Other"] = "Other"
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    urgency: Literal["Low", "Medium", "High", "Critical"] = "Low"
    is_spam: bool = False

    @field_validator('sentiment_score', mode='before')
    def round_score(cls, v):
        return round(float(v), 2)