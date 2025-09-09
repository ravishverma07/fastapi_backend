import logging
from typing import Optional, Type

import aiohttp
from fastapi import Depends, HTTPException
from pydantic import ValidationError
from starlette import status
from starlette.requests import Request

from account.schema import UserResponseSchema
from auth_module import auth0
from auth_module.abstract_authorization import AbstractAuthProvider
from auth_module.dependencies import Auth0JWT, oauth2_scheme
from auth_module.service import get_user_via_auth
from constant import AUTH0_DOMAIN

logger = logging.getLogger(__name__)


class Auth0AuthProvider(AbstractAuthProvider):
    @classmethod
    async def get_current_user(
        cls, request: Request, security: str = Depends(oauth2_scheme)
    ) -> UserResponseSchema:
        token = await cls.get_validated_auth0_jwt(security)
        logger.info(f"User token info {token}")
        db_user = await cls._fetch_user_from_cache_or_db(token)
        if db_user is None:
            if token.email is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Missing Required Field `Email`",
                )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="There's no such account & it should be created before accessing the API",
            )
        return db_user

    @classmethod
    async def get_validated_auth0_jwt(
        cls, token: str = Depends(oauth2_scheme)
    ) -> Auth0JWT:
        try:
            # Extract the actual token from "Bearer <token>"
            access_token = token.split(" ", 1)[-1]

            # Get basic JWT payload
            jwt_raw_resposne = await auth0.get_auth_payload(access_token)
            logger.info(f"JWT payload: {jwt_raw_resposne}")

            # Fetch user data from userinfo endpoint
            userinfo_data = await cls._fetch_userinfo(access_token)
            logger.info(f"Userinfo data: {userinfo_data}")

            # Merge JWT payload with userinfo data
            merged_data = {**jwt_raw_resposne, **userinfo_data}
            logger.info(f"Merged user data: {merged_data}")

            auth_jwt = Auth0JWT(**merged_data)
            return auth_jwt
        except ValidationError as error:
            logger.info("get_current_user_jwt validation error", extra={"error": error})
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(error),
            )
        except Exception as error:
            logger.error(f"Error fetching user data: {error}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(error),
            )

    @classmethod
    async def _fetch_userinfo(cls, access_token: str) -> dict:
        """Fetch user information from Auth0 userinfo endpoint."""
        userinfo_url = f"https://{AUTH0_DOMAIN}/userinfo"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(userinfo_url, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"Failed to fetch userinfo: {response.status}")
                    return {}

    @classmethod
    async def _fetch_user_from_cache_or_db(
        cls, token: Auth0JWT
    ) -> Optional[UserResponseSchema]:
        # db_user = await INVENTORY_REDIS.get_user_from_cache(token.sub)
        # if db_user is not None:
        #     return db_user
        # let's check the user on db
        db_user = await get_user_via_auth(auth_id=token.sub)
        if db_user is not None:
            # set value to redis for next time easy access
            # await INVENTORY_REDIS.set_user_in_cache(user=db_user, subject=token.sub)
            # logger.debug("Cache miss for Redis on %s - fetched from db", token.sub)
            return db_user
        return None

    # @classmethod
    # async def get_current_user_for_socket(cls, token: str) -> Optional[User]:
    #     try:
    #         auth_jwt = Auth0JWT(**await auth0.get_auth_payload(token.split(" ", 1)[-1]))
    #     except ValidationError as error:
    #         # logger.info("get_current_user_for_socket validation error", extra={"error": error})
    #         return None
    #     except JWTError as error:
    #         # logger.info("get_current_user_for_socket jwt error", extra={"error": error})
    #         return None
    #     except auth0.AuthError as error:
    #         # logger.info("get_current_user_for_socket auth error", extra={"error": error})
    #         raise ConnectionRefusedError(error.error["code"])
    #     except ClientConnectorError as error:
    #         # logger.info("client connection error auth error", extra={"error": error})
    #         raise ConnectionRefusedError("server_error")
    #     return await cls._fetch_user_from_cache_or_db(auth_jwt)


def get_auth_provider() -> Type[AbstractAuthProvider]:
    return Auth0AuthProvider
