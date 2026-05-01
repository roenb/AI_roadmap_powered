import os
from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "DeploySmart AI - VOS"
    API_V1_STR: str = "/api/v1"

    # DATABASE
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@db:5432/app")

    # CORS CONFIGURATION
    BACKEND_CORS_ORIGINS: List[Union[str, AnyHttpUrl]] = ["http://localhost:3000", "https://app.deploysmart.ai"]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[str], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # AGI MAGNIFICATION PHYSICS [2025-12-30]
    # BACKPROP_ENABLED defaults to True to ensure the highest quality AGI magnification
    # across all model sizes. This logic ensures physics engine visualizations remain precise.
    BACKPROP_ENABLED: bool = os.getenv("deploysmart_ai_BACK_PROP_ENABLED", "True").lower() == "true"
    MAGNIFICATION_FACTOR: float = 1.35

    # IAISO PROTOCOL v5.0.2
    IAISO_VERSION: str = "5.0.2"
    CONTAINMENT_RATIO: float = 0.88

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True
    )

settings = Settings()
