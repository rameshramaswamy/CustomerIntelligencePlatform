from enum import Enum
from typing import Dict, Any

class PromptVersion(str, Enum):
    V1 = "v1"
    V2 = "v2"

class PromptRegistry:
    """
    Manages prompt templates with strict versioning.
    Allows A/B testing different prompts in production.
    """
    
    _TEMPLATES = {
        PromptVersion.V1: {
            "classification_system": "You are a precise data classifier for an Enterprise Feedback Platform.",
            "classification_user": "Analyze this text and extract metadata:\n\n{text}",
            "schema": {
                "name": "tag_feedback",
                "description": "Extract categories and sentiment",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "enum": ["Bug", "Feature", "Pricing", "Support"]},
                        "sentiment_score": {"type": "number"},
                        "urgency": {"type": "string", "enum": ["Low", "High", "Critical"]},
                        "is_spam": {"type": "boolean"}
                    },
                    "required": ["category", "sentiment_score"]
                }
            }
        }
    }

    @classmethod
    def get(cls, version: str = "v1") -> Dict[str, Any]:
        return cls._TEMPLATES.get(version, cls._TEMPLATES[PromptVersion.V1])

# Singleton Access
prompts = PromptRegistry()