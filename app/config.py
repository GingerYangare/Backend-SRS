from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SGC-Med API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./sgc_med.db"
    secret_key: str = "change-this-secret-key-before-deploying"
    access_token_minutes: int = 15
    admin_username: str = "admin"
    admin_password: str = "Admin123456"
    admin_email: str = "admin@sgcmed.local"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    iva_rate: float = 0.15

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
