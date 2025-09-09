from typing import List, Optional

from fastapi.openapi.models import OAuthFlowImplicit, OAuthFlows
from fastapi.security import OAuth2
from pydantic import BaseModel

from constant import AUTH0_API_AUDIENCE, AUTH0_DOMAIN

oauth2_scheme = OAuth2(
    flows=OAuthFlows(
        implicit=OAuthFlowImplicit(
            authorizationUrl=f"https://{AUTH0_DOMAIN.rstrip('/')}/authorize?audience={AUTH0_API_AUDIENCE}&scope=openid profile email"
        )
    )
)


class Auth0JWT(BaseModel):
    sub: str
    exp: int
    scope: Optional[str] = ""
    permissions: Optional[List[str]] = None
    email: Optional[str] = None
    name: Optional[str] = ""
    phone: Optional[str] = None
    nickname: Optional[str] = None
    picture: Optional[str] = None
    email_verified: Optional[bool] = None
    updated_at: Optional[str] = None
    test: Optional[str] = None  # Custom claim from action

    class Config:
        extra = "allow"  # Allow extra fields for namespaced claims
