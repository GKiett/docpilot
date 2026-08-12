from pathlib import Path

from src.config.settings import DatabaseSettings, EmbeddingSettings

ENV_EXAMPLE_PATH = Path(".env.example")

REQUIRED_ENV_KEYS = {
    "APP_NAME",
    "APP_ENV",
    "APP_HOST",
    "APP_PORT",
    "LOG_LEVEL",
    "API_V1_PREFIX",
    "CORS_ALLOWED_ORIGINS",
    "POSTGRES_DSN",
    "REDIS_URL",
    "CHROMA_HOST",
    "CHROMA_PORT",
    "EMBEDDING_MODEL",
    "EMBEDDING_BATCH_SIZE",
    "LITELLM_BASE_URL",
    "LITELLM_API_KEY",
    "LANGFUSE_HOST",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
    "MINIO_ENDPOINT",
    "MINIO_ACCESS_KEY",
    "MINIO_SECRET_KEY",
}

SECRET_ENV_KEYS = {
    "POSTGRES_DSN",
    "REDIS_URL",
    "LITELLM_API_KEY",
    "LANGFUSE_SECRET_KEY",
    "MINIO_ACCESS_KEY",
    "MINIO_SECRET_KEY",
}


def _read_env_example() -> dict[str, str]:
    values: dict[str, str] = {}

    for raw_line in ENV_EXAMPLE_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#"):
            continue

        key, separator, value = line.partition("=")

        if separator:
            values[key.strip()] = value.strip()

    return values


def test_env_example_contains_required_keys() -> None:
    values = _read_env_example()

    assert REQUIRED_ENV_KEYS <= values.keys()


def test_env_example_does_not_contain_secrets() -> None:
    values = _read_env_example()

    for key in SECRET_ENV_KEYS:
        assert values[key] == ""


def test_empty_optional_environment_values_are_ignored(monkeypatch) -> None:
    monkeypatch.setenv("POSTGRES_DSN", "")
    monkeypatch.setenv("EMBEDDING_BATCH_SIZE", "")

    database_settings = DatabaseSettings(_env_file=None)
    embedding_settings = EmbeddingSettings(_env_file=None)

    assert database_settings.dsn is None
    assert embedding_settings.batch_size is None