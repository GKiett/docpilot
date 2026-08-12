import pytest
from pydantic import ValidationError

from src.config.settings import (
    DatabaseSettings,
    LangfuseSettings,
    LiteLLMSettings,
    MinIOSettings,
    RedisSettings,
    Settings,
)


def test_grouped_settings_load_from_environment(monkeypatch) -> None:
    monkeypatch.setenv(
        "POSTGRES_DSN",
        "postgresql+asyncpg://docpilot:password@postgres:5432/docpilot",
    )
    monkeypatch.setenv("REDIS_URL", "redis://redis-stack:6379/0")
    monkeypatch.setenv("CHROMA_HOST", "chromadb-test")
    monkeypatch.setenv("CHROMA_PORT", "9000")
    monkeypatch.setenv("EMBEDDING_MODEL", "test-embedding-model")
    monkeypatch.setenv("EMBEDDING_BATCH_SIZE", "16")
    monkeypatch.setenv("LITELLM_BASE_URL", "http://litellm-test:4000")
    monkeypatch.setenv("LITELLM_API_KEY", "litellm-test-secret")
    monkeypatch.setenv("LANGFUSE_HOST", "http://langfuse-test:3000")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "langfuse-public")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "langfuse-secret")
    monkeypatch.setenv("MINIO_ENDPOINT", "minio-test:9000")
    monkeypatch.setenv("MINIO_ACCESS_KEY", "minio-access")
    monkeypatch.setenv("MINIO_SECRET_KEY", "minio-secret")

    app_settings = Settings()

    assert app_settings.database.dsn is not None
    assert (
        app_settings.database.dsn.get_secret_value()
        == "postgresql+asyncpg://docpilot:password@postgres:5432/docpilot"
    )

    assert app_settings.redis.url is not None
    assert app_settings.redis.url.get_secret_value() == "redis://redis-stack:6379/0"

    assert app_settings.chroma.host == "chromadb-test"
    assert app_settings.chroma.port == 9000

    assert app_settings.embedding.model == "test-embedding-model"
    assert app_settings.embedding.batch_size == 16

    assert app_settings.litellm.base_url == "http://litellm-test:4000"
    assert app_settings.litellm.api_key is not None
    assert app_settings.litellm.api_key.get_secret_value() == "litellm-test-secret"

    assert app_settings.langfuse.host == "http://langfuse-test:3000"
    assert app_settings.langfuse.public_key == "langfuse-public"
    assert app_settings.langfuse.secret_key is not None
    assert app_settings.langfuse.secret_key.get_secret_value() == "langfuse-secret"

    assert app_settings.minio.endpoint == "minio-test:9000"
    assert app_settings.minio.access_key == "minio-access"
    assert app_settings.minio.secret_key is not None
    assert app_settings.minio.secret_key.get_secret_value() == "minio-secret"


def test_secrets_do_not_have_code_defaults() -> None:
    assert DatabaseSettings.model_fields["dsn"].default is None
    assert RedisSettings.model_fields["url"].default is None
    assert LiteLLMSettings.model_fields["api_key"].default is None
    assert LangfuseSettings.model_fields["secret_key"].default is None
    assert MinIOSettings.model_fields["secret_key"].default is None


def test_existing_app_settings_remain_compatible() -> None:
    app_settings = Settings.model_validate(
        {
            "app_name": "docpilot-test",
            "app_env": "development",
            "cors_allowed_origins": "",
        }
    )

    assert app_settings.app_name == "docpilot-test"
    assert app_settings.app_env == "development"
    assert app_settings.get_cors_allowed_origins() == ["*"]

def test_development_allows_missing_external_service_secrets(
    monkeypatch,
    tmp_path,
) -> None:
    monkeypatch.chdir(tmp_path)

    required_variables = (
        "POSTGRES_DSN",
        "REDIS_URL",
        "LITELLM_API_KEY",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
        "MINIO_ACCESS_KEY",
        "MINIO_SECRET_KEY",
    )

    for variable in required_variables:
        monkeypatch.delenv(variable, raising=False)

    app_settings = Settings(app_env="development")

    assert app_settings.app_env == "development"
    assert app_settings.database.dsn is None
    assert app_settings.redis.url is None
    assert app_settings.litellm.api_key is None


def test_production_fails_when_required_configuration_is_missing(
    monkeypatch,
    tmp_path,
) -> None:
    monkeypatch.chdir(tmp_path)

    required_variables = (
        "POSTGRES_DSN",
        "REDIS_URL",
        "LITELLM_API_KEY",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
        "MINIO_ACCESS_KEY",
        "MINIO_SECRET_KEY",
    )

    for variable in required_variables:
        monkeypatch.delenv(variable, raising=False)

    with pytest.raises(ValidationError) as exc_info:
        Settings(app_env="production")

    error_message = str(exc_info.value)

    for variable in required_variables:
        assert variable in error_message


def test_production_accepts_complete_required_configuration(
    monkeypatch,
    tmp_path,
) -> None:
    monkeypatch.chdir(tmp_path)

    monkeypatch.setenv(
        "POSTGRES_DSN",
        "postgresql+asyncpg://docpilot:test@postgres:5432/docpilot",
    )
    monkeypatch.setenv(
        "REDIS_URL",
        "redis://redis-stack:6379/0",
    )
    monkeypatch.setenv(
        "LITELLM_API_KEY",
        "test-litellm-key",
    )
    monkeypatch.setenv(
        "LANGFUSE_PUBLIC_KEY",
        "test-langfuse-public-key",
    )
    monkeypatch.setenv(
        "LANGFUSE_SECRET_KEY",
        "test-langfuse-secret-key",
    )
    monkeypatch.setenv(
        "MINIO_ACCESS_KEY",
        "test-minio-access-key",
    )
    monkeypatch.setenv(
        "MINIO_SECRET_KEY",
        "test-minio-secret-key",
    )

    app_settings = Settings(app_env="production")

    assert app_settings.app_env == "production"
    assert app_settings.database.dsn is not None
    assert app_settings.redis.url is not None
    assert app_settings.litellm.api_key is not None
    assert app_settings.langfuse.public_key == "test-langfuse-public-key"
    assert app_settings.langfuse.secret_key is not None
    assert app_settings.minio.access_key == "test-minio-access-key"
    assert app_settings.minio.secret_key is not None