from functools import lru_cache

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _settings_config(env_prefix: str = "") -> SettingsConfigDict:
    return SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix=env_prefix,
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )


class BaseDocPilotSettings(BaseSettings):
    model_config = _settings_config()


class AppSettings(BaseDocPilotSettings):
    app_name: str = "docpilot-api"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    cors_allowed_origins: str = ""

    def get_cors_allowed_origins(self) -> list[str]:
        configured_origins = [
            origin.strip()
            for origin in self.cors_allowed_origins.split(",")
            if origin.strip()
        ]

        if configured_origins:
            return configured_origins

        if self.app_env.lower() == "development":
            return ["*"]

        return []


class DatabaseSettings(BaseDocPilotSettings):
    model_config = _settings_config("POSTGRES_")

    dsn: SecretStr | None = None


class RedisSettings(BaseDocPilotSettings):
    model_config = _settings_config("REDIS_")

    url: SecretStr | None = None


class ChromaSettings(BaseDocPilotSettings):
    model_config = _settings_config("CHROMA_")

    host: str = "chromadb"
    port: int = 8000


class EmbeddingSettings(BaseDocPilotSettings):
    model_config = _settings_config("EMBEDDING_")

    model: str = "BAAI/bge-m3"
    batch_size: int | None = Field(default=None, ge=1)


class LiteLLMSettings(BaseDocPilotSettings):
    model_config = _settings_config("LITELLM_")

    base_url: str = "http://litellm:4000"
    api_key: SecretStr | None = None


class LangfuseSettings(BaseDocPilotSettings):
    model_config = _settings_config("LANGFUSE_")

    host: str = "http://langfuse:3000"
    public_key: str | None = None
    secret_key: SecretStr | None = None


class MinIOSettings(BaseDocPilotSettings):
    model_config = _settings_config("MINIO_")

    endpoint: str = "minio:9000"
    access_key: str | None = None
    secret_key: SecretStr | None = None


class GuardrailSettings(BaseDocPilotSettings):
    """Reserved for guardrail configuration introduced in Step 13."""

    model_config = _settings_config("GUARDRAIL_")


class Settings(AppSettings):
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    chroma: ChromaSettings = Field(default_factory=ChromaSettings)
    embedding: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
    litellm: LiteLLMSettings = Field(default_factory=LiteLLMSettings)
    langfuse: LangfuseSettings = Field(default_factory=LangfuseSettings)
    minio: MinIOSettings = Field(default_factory=MinIOSettings)
    guardrails: GuardrailSettings = Field(default_factory=GuardrailSettings)

    @model_validator(mode="after")
    def validate_production_configuration(self) -> "Settings":
        if self.app_env.lower() != "production":
            return self

        missing: list[str] = []

        if (
            self.database.dsn is None
            or not self.database.dsn.get_secret_value().strip()
        ):
            missing.append("POSTGRES_DSN")

        if (
            self.redis.url is None
            or not self.redis.url.get_secret_value().strip()
        ):
            missing.append("REDIS_URL")

        if (
            self.litellm.api_key is None
            or not self.litellm.api_key.get_secret_value().strip()
        ):
            missing.append("LITELLM_API_KEY")

        if (
            not self.langfuse.public_key
            or not self.langfuse.public_key.strip()
        ):
            missing.append("LANGFUSE_PUBLIC_KEY")

        if (
            self.langfuse.secret_key is None
            or not self.langfuse.secret_key.get_secret_value().strip()
        ):
            missing.append("LANGFUSE_SECRET_KEY")

        if (
            not self.minio.access_key
            or not self.minio.access_key.strip()
        ):
            missing.append("MINIO_ACCESS_KEY")

        if (
            self.minio.secret_key is None
            or not self.minio.secret_key.get_secret_value().strip()
        ):
            missing.append("MINIO_SECRET_KEY")

        if missing:
            missing_variables = ", ".join(missing)
            raise ValueError(
                "Missing required production configuration: "
                f"{missing_variables}"
            )

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()