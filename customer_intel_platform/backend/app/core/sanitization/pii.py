import re
from abc import ABC, abstractmethod

# Abstract Base Class for Sanitizers
class BaseSanitizer(ABC):
    @abstractmethod
    def sanitize(self, text: str) -> str:
        pass

class RegexSanitizer(BaseSanitizer):
    EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    PHONE_REGEX = r'\b(?:\+?(\d{1,3}))?[-. (]*(\d{3})[-. )]*(\d{3})[-. ]*(\d{4})\b'
    
    def sanitize(self, text: str) -> str:
        if not text: return ""
        text = re.sub(self.EMAIL_REGEX, '<EMAIL>', text)
        text = re.sub(self.PHONE_REGEX, '<PHONE>', text)
        return text

class PresidioSanitizer(BaseSanitizer):
    # Placeholder for Microsoft Presidio implementation
    def sanitize(self, text: str) -> str:
        # Import presidio_analyzer...
        return text 

# Factory to get the configured sanitizer
def get_sanitizer() -> BaseSanitizer:
    # In production, check settings.PII_ENGINE ("regex" or "presidio")
    return RegexSanitizer()

sanitizer = get_sanitizer()