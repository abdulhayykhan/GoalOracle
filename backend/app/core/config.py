from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application configuration loaded from environment variables.
    Uses pydantic-settings to automatically read from .env file and environment.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Database
    DATABASE_URL: str

    # football-data.org API
    FOOTBALL_DATA_API_KEY: str

    # Security
    ADMIN_SECRET: str

    # Google Cloud Storage — ML model persistence
    GCS_BUCKET_NAME: str
    GCS_MODEL_PATH: str
    GOOGLE_CLOUD_PROJECT: str

    # Prediction engine tuning
    MONTE_CARLO_ITERATIONS: int = 10000
    ELO_ML_BLEND_WEIGHT: float = 0.4


settings = Settings()
