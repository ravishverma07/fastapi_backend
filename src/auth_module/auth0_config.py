from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from yarl import URL

import constant


class Routes:
    token_url: URL = URL(constant.AUTH0_URL) / "oauth" / "token"
    api_url_base: URL = URL(constant.AUTH0_URL) / "api" / "v2"
    users: URL = api_url_base / "users"


class Auth0Config(BaseSettings):
    routes: Routes = Routes()
    management_api_audience: str = str(routes.api_url_base) + "/"

    model_config = SettingsConfigDict(
        env_prefix="AUTH0_", env_file=".env", extra="ignore"
    )


@lru_cache(maxsize=1)
def get_auth0_config() -> Auth0Config:
    return Auth0Config()


AUTH0_CONFIG = get_auth0_config()
