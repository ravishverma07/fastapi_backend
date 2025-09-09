import os
from enum import Enum
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Environment(str, Enum):
    prod = "prod"
    staging = "staging"
    dev = "dev"
    local = "local"


class LoggingSettings(BaseSettings):
    log_level: str = "INFO"
    logging_enabled: bool = True
    log_string_format: str = """{
        "Name":            "name",
        "Levelname":       "levelname",
        "Filename":        "filename",
        "Lineno":          "lineno",
        "Asctime":         "asctime",
        "Message":         "message"
    }"""
    json_pretty: bool = False
    json_logging: bool = False


class DatabaseSettings(BaseSettings):
    DB_HOST: str = os.environ["DB_HOST"]
    DB_USER: str = os.environ["DB_USER"]
    DB_PASSWORD: str = os.environ["DB_PASSWORD"]
    DB_DATABASE: str = os.environ["DB_DATABASE"]
    DB_PORT: str = os.environ["DB_PORT"]
    DATABASE_URL: str = (
        f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_DATABASE}"
    )
    CONNECTION_ARGS: Dict[str, Any] = {"statement_cache_size": 0}

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class AppSettings(BaseSettings):
    hostname: str = "localhost"
    deployment_name: str = "notset"
    version: str = "1.0.0"
    environment: Environment = Environment.local
    sentry_dsn: Optional[str] = None
    sentry_environment: str = "local"
    logging_settings: LoggingSettings = LoggingSettings()
    secret_key: str = os.environ["SECRET_KEY"]
    algorithm: str = os.environ["ALGORITHM"]
    worker_count: int = int(os.environ.get("WORKER_COUNT", 1))

    # Auth0 Configuration
    auth0_domain: str = os.environ.get("AUTH0_DOMAIN", "")
    auth0_url: str = os.environ.get("AUTH0_URL", "")
    auth0_api_audience: str = os.environ.get("AUTH0_API_AUDIENCE", "")
    auth0_algorithms: str = os.environ.get("AUTH0_ALGORITHMS", "RS256")
    auth0_client_id: str = os.environ.get("AUTH0_CLIENT_ID", "")
    auth0_api_client_secret: str = os.environ.get("AUTH0_API_CLIENT_SECRET", "")

    # Email (SMTP) Configuration
    smtp_host: str = os.environ.get("SMTP_HOST", "")
    smtp_port: int = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user: str = os.environ.get("SMTP_USER", "")
    smtp_password: str = os.environ.get("SMTP_PASSWORD", "")
    smtp_from_email: str = os.environ.get("SMTP_FROM_EMAIL", "no-reply@example.com")
    smtp_from_name: str = os.environ.get("SMTP_FROM_NAME", "Kirayepe")
    smtp_use_tls: bool = os.environ.get("SMTP_USE_TLS", "true").lower() == "true"
    smtp_use_ssl: bool = os.environ.get("SMTP_USE_SSL", "false").lower() == "true"

    # File Upload Configuration
    upload_dir: str = os.environ.get("UPLOAD_DIR", "uploads")
    max_file_size: int = int(
        os.environ.get("MAX_FILE_SIZE", "10485760")
    )  # 10MB default
    allowed_image_types: list = ["image/jpeg", "image/png", "image/gif", "image/webp"]

    # S3 Configuration
    s3_enabled: bool = os.environ.get("S3_ENABLED", "false").lower() == "true"
    s3_bucket_name: str = os.environ.get("S3_BUCKET_NAME", "")
    s3_region: str = os.environ.get("S3_REGION", "us-east-1")
    s3_access_key_id: str = os.environ.get("S3_ACCESS_KEY_ID", "")
    s3_secret_access_key: str = os.environ.get("S3_SECRET_ACCESS_KEY", "")
    s3_endpoint_url: str = os.environ.get(
        "S3_ENDPOINT_URL", ""
    )  # For custom S3-compatible services
    s3_cdn_url: str = os.environ.get("S3_CDN_URL", "")  # CDN URL for serving images

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


APPLICATION_SETTINGS = AppSettings()
database_setting = DatabaseSettings()
