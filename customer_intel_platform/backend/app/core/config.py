from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Customer Intelligence Platform"
    ENVIRONMENT: str = "production" # dev, staging, production
    
    # Database (Pool Tuning)
    DATABASE_URL: str
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256" # Or RS256 for Auth0
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    # CORS: List of allowed origins (e.g., https://dashboard.corp.com)
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []

    # LLM Configuration
    LLM_PRIMARY_MODEL: str = "gpt-4o"
    LLM_FALLBACK_MODELS: str = "azure/gpt-4o,claude-3-opus" # Comma separated
    LLM_EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # Prompt Management
    PROMPT_VERSION: str = "v1"

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # Logging
    LOG_LEVEL: str = "INFO"
    JSON_LOGS: bool = True

    model_config = SettingsConfigDict(
        env_file=".env", 
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()