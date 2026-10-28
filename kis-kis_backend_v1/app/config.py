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
    gigachat_model: str = Field(default="GigaChat-2-Max", alias="GIGACHAT_MODEL")

    # Child session tokens (JWT issued by backend for child app)
    child_token_secret: str = Field(alias="CHILD_TOKEN_SECRET")
    child_token_ttl_seconds: int = Field(
        default=86400, alias="CHILD_TOKEN_TTL_SECONDS"
    )
    parent_token_secret: str | None = Field(default=None, alias="PARENT_TOKEN_SECRET")
    parent_token_ttl_seconds: int = Field(
        default=604800, alias="PARENT_TOKEN_TTL_SECONDS"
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

    @property
    def parent_jwt_secret(self) -> str:
        return self.parent_token_secret or self.child_token_secret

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


settings = Settings()
