from abc import ABC, abstractmethod

from fastapi import Request

from account.schema import UserResponseSchema


class AuthProviderError(Exception):
    pass


class NotSupportedError(AuthProviderError):
    pass


class PartnerUserNotFound(AuthProviderError):
    pass


class AbstractAuthProvider(ABC):
    @classmethod
    @abstractmethod
    async def get_current_user(
        cls, request: Request, security: str
    ) -> UserResponseSchema:
        pass
