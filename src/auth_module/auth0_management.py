import json
import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional
from uuid import UUID

import aiohttp
import yarl
from aiohttp.hdrs import METH_DELETE, METH_GET, METH_POST
from starlette.status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
    HTTP_204_NO_CONTENT,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
)

import constant
from account.schema import CustomUserSchema
from auth_module.auth0_config import AUTH0_CONFIG

logger = logging.getLogger(__name__)


class ManagementApiException(ValueError):
    pass


async def get_token() -> Optional[str]:
    payload = {
        "client_id": constant.AUTH0_CLIENT_ID,
        "client_secret": constant.AUTH0_API_CLIENT_SECRET,
        "audience": AUTH0_CONFIG.management_api_audience,
        "grant_type": "client_credentials",
    }
    session = aiohttp.ClientSession()
    response = await session.post(
        AUTH0_CONFIG.routes.token_url,
        data=json.dumps(payload),
        headers={"content-type": "application/json"},
    )
    if response.status != HTTP_200_OK:

        logger.error(
            "Token request failed.",
            extra={
                "response_status": response.status,
                "token_url": AUTH0_CONFIG.routes.token_url,
                "payload": payload,
            },
        )
        await session.close()
        return None
    json_response = await response.json()
    await session.close()
    return json_response.get("access_token")


@dataclass
class Auth0ManagementApiClient:
    _token: Optional[str] = None

    async def delete_user(self, auth0_id: str):
        """Deletes user from auth0.com basing on auth0_id from auth0_mapping table."""
        response = await self._call_api(
            METH_DELETE, AUTH0_CONFIG.routes.users / auth0_id
        )
        if response.status > HTTP_204_NO_CONTENT:
            logger.error(
                f"An error occurred during deleting user id {auth0_id} from auth0.com",
                extra={
                    "auth0_id": auth0_id,
                    "status_code": response.status,
                    "text": await response.text(),
                },
            )
            return await response.text()
        logger.info(
            f"User with id {auth0_id} was deleted from auth0.com successfully.",
            extra={"auth0_id": auth0_id, "text": await response.text()},
        )

    async def add_user(self, new_user: Dict[str, str]):
        """Add new user on auth0."""
        new_user.pop("phone")
        email = new_user["email"]
        response = await self._call_api_with_payload(
            METH_POST, AUTH0_CONFIG.routes.users, new_user
        )
        if response.status != HTTP_201_CREATED:
            logger.error(f"An error occurred during adding {email} on auth0.com")
            return await response.text()
        elif response.status == HTTP_409_CONFLICT:
            logger.error(f"User {email} already exists on auth0.com")
            return await response.text()
        logger.info(f"User {email} is added on auth0.com successfully.")
        return await response.json()

    async def get_user(self, auth0_id: str) -> Optional[Dict]:
        """Returns user account details from auth0.com basing on auth0_id from auth0_mapping table."""
        url = AUTH0_CONFIG.routes.users / auth0_id
        response = await self._call_api(METH_GET, url)
        if response.status == HTTP_404_NOT_FOUND:
            logger.error(
                f"User not exist on auth0 with id {auth0_id}",
                extra={
                    "auth0_id": auth0_id,
                    "status_code": response.status,
                    "text": await response.text(),
                },
            )
            return None
        if response.status != HTTP_200_OK:
            logger.error(
                f"An error occurred during loading user {auth0_id} data from auth0.com",
                extra={
                    "auth0_id": auth0_id,
                    "status_code": response.status,
                    "text": await response.text(),
                },
            )
            return None
        logger.info(
            f"User with id {auth0_id} found.",
            extra={"auth0_id": auth0_id, "text": await response.text()},
        )
        return await response.json()

    @property
    def token(self):
        if self._token is None:
            raise ValueError("Token was not obtained for Auth0 Management API")
        return self._token

    async def _call_api(self, method: str, url: yarl.URL) -> aiohttp.ClientResponse:
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self.token}",
        }
        session = aiohttp.ClientSession()
        response = await session.request(method=method, url=url, headers=headers)
        await session.close()
        return response

    async def _call_api_with_payload(
        self, method: str, url: yarl.URL, payload: Dict[str, str]
    ) -> aiohttp.ClientResponse:
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self.token}",
        }
        session = aiohttp.ClientSession()
        response = await session.request(
            method=method, url=url, headers=headers, json=payload
        )
        await session.close()
        return response

    async def __aenter__(self):
        self._token = await get_token()
        if self._token is None:
            raise ValueError("Token was not obtained for Auth0 Management API")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


async def delete_user_from_auth0(auth0_id: UUID, db) -> bool:
    async with Auth0ManagementApiClient() as client:
        user_data = await client.get_user(auth0_id)
        if not user_data:
            return True
        if user_data:
            response_text = await client.delete_user(auth0_id)
            if response_text is not None:
                raise ManagementApiException(response_text)
        return True


async def create_new_user_on_auth0(new_user: CustomUserSchema) -> Dict[str, Any]:
    async with Auth0ManagementApiClient() as client:
        user_data = await client.add_user(new_user.dict())
        if isinstance(user_data, str):
            raise ManagementApiException(user_data)
        return user_data


async def get_user_from_auth0(auth0_id: str) -> Dict[str, Any]:
    async with Auth0ManagementApiClient() as client:
        user_data = await client.get_user(auth0_id)
        if isinstance(user_data, str):
            raise ManagementApiException(user_data)
        return user_data
