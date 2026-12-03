"""分层配置：pydantic-settings 读取 YAML（非敏感）+ 环境变量（敏感）。

优先级（从高到低）：初始化入参 > 进程环境变量 > .env 文件 > conf/app_config.yaml > 字段默认值。
敏感项（数据库口令 / LLM api_key / JWT secret / Redis 口令）只从环境变量或 .env 注入，不写进 YAML。
"""
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

BASE_DIR = Path(__file__).resolve().parents[2]


class DatabaseSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "data_agent_meta"


class LLMSettings(BaseModel):
    model_name: str = "deepseek-chat"
    base_url: str = ""
    api_key: str = ""
    temperature: float = 0.0


class EmbeddingSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8081
    model: str = "bge-m3"


class RerankSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8082
    model: str = ""


class JWTSettings(BaseModel):
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7


class AdminSettings(BaseModel):
    """初始管理员（make init-admin 使用，口令从环境变量 ADMIN__PASSWORD 注入）。"""

    username: str = "admin"
    password: str = ""


class QdrantSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 6333
    embedding_size: int = 1024


class ElasticsearchSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 9200
    index_name: str = "data-agent-value"


class RedisSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 6379
    password: str = ""


class SQLSecuritySettings(BaseModel):
    max_execution_time_ms: int = 30000
    max_result_rows: int = 10000


class OTelSettings(BaseModel):
    service_name: str = "data-agent"
    endpoint: str = ""  # OTLP collector endpoint（http://host:4318），为空则不导出


class LangfuseSettings(BaseModel):
    public_key: str = ""
    secret_key: str = ""
    host: str = ""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        yaml_file=BASE_DIR / "conf" / "app_config.yaml",
        yaml_file_encoding="utf-8",
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # 优先级：init > 进程环境变量 > .env > YAML > secrets（敏感项靠 env/.env 覆盖 YAML 默认值）
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            YamlConfigSettingsSource(settings_cls),
            file_secret_settings,
        )

    app_name: str = "数据通达"
    debug: bool = False

    db_meta: DatabaseSettings = DatabaseSettings()
    db_dw: DatabaseSettings = DatabaseSettings()
    llm: LLMSettings = LLMSettings()
    embedding: EmbeddingSettings = EmbeddingSettings()
    rerank: RerankSettings = RerankSettings()
    jwt: JWTSettings = JWTSettings()
    admin: AdminSettings = AdminSettings()
    qdrant: QdrantSettings = QdrantSettings()
    es: ElasticsearchSettings = ElasticsearchSettings()
    redis: RedisSettings = RedisSettings()
    sql_security: SQLSecuritySettings = SQLSecuritySettings()
    otel: OTelSettings = OTelSettings()
    langfuse: LangfuseSettings = LangfuseSettings()

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
