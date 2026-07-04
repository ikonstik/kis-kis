from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    db_host: str = Field(alias="DB_HOST")
    db_port: int = Field(alias="DB_PORT")
    db_user: str = Field(alias="DB_USER")
    db_password: str = Field(alias="DB_PASSWORD")
    db_name: str = Field(alias="DB_NAME")

    # GigaChat
    gigachat_client_id: str = Field(alias="GIGACHAT_CLIENT_ID")
    gigachat_client_secret: str = Field(alias="GIGACHAT_CLIENT_SECRET")
    gigachat_api_url: str = Field(alias="GIGACHAT_API_URL")
    gigachat_scope: str = Field(default="GIGACHAT_API_PERS", alias="GIGACHAT_SCOPE")
    gigachat_verify_ssl_certs: bool = Field(
        default=False, alias="GIGACHAT_VERIFY_SSL_CERTS"
    )
    gigachat_model: str = Field(default="GigaChat", alias="GIGACHAT_MODEL")
    
    fallback_cache_ttl: int = Field(alias="FALLBACK_CACHE_TTL")
    fallback_cache_max_size: int = Field(alias="FALLBACK_CACHE_MAX_SIZE")

    # Child session tokens (JWT issued by backend for child app)
    child_token_secret: str = Field(alias="CHILD_TOKEN_SECRET")
    child_token_ttl_seconds: int = Field(
        default=86400, alias="CHILD_TOKEN_TTL_SECONDS"
    )
    auth_rate_limit: str = Field(default="30/minute", alias="AUTH_RATE_LIMIT")
    parent_rate_limit: str = Field(default="60/minute", alias="PARENT_RATE_LIMIT")
    chat_rate_limit: str = Field(default="30/minute", alias="CHAT_RATE_LIMIT")
    message_rate_limit: str = Field(default="15/minute", alias="MESSAGE_RATE_LIMIT")

    # Application
    app_env: str = Field(default="development", alias="APP_ENV")
    cors_origins: str = Field(default="*", alias="CORS_ORIGINS")
    uvicorn_workers: int = Field(default=1, alias="UVICORN_WORKERS")
    run_migrations: bool = Field(default=True, alias="RUN_MIGRATIONS")
    enable_api_docs: bool = Field(default=True, alias="ENABLE_API_DOCS")

    # Firebase
    firebase_project_id: str = Field(alias="FIREBASE_PROJECT_ID")
    firebase_private_key_id: str = Field(alias="FIREBASE_PRIVATE_KEY_ID")
    firebase_private_key: str = Field(alias="FIREBASE_PRIVATE_KEY")
    firebase_client_email: str = Field(alias="FIREBASE_CLIENT_EMAIL")
    firebase_client_id: str = Field(alias="FIREBASE_CLIENT_ID")
    firebase_storage_bucket: str = Field(alias="FIREBASE_STORAGE_BUCKET")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://"
            f"{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}"
            f"/{self.db_name}"
        )

    @property
    def alembic_database_url(self) -> str:
        return (
            f"postgresql+psycopg://"
            f"{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}"
            f"/{self.db_name}"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}

    @property
    def firebase_credentials_dict(self) -> dict:
        """Преобразует строку приватного ключа в словарь для инициализации SDK."""
        return {
            "type": "service_account",
            "project_id": self.firebase_project_id,
            "private_key_id": self.firebase_private_key_id,
            "private_key": self.firebase_private_key.replace("\\n", "\n"),
            "client_email": self.firebase_client_email,
            "client_id": self.firebase_client_id,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_x509_cert_url": f"https://www.googleapis.com/robot/v1/metadata/x509/{self.firebase_client_email}",
            "universe_domain": "googleapis.com",
        }


settings = Settings()
