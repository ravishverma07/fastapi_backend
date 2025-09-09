import logging
from typing import Optional

from account.crud import get_user_by_auth_id
from account.schema import UserResponseSchema
from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from easy_rent.dependencies import database_connect

logger = logging.getLogger(__name__)


@database_connect
async def get_user_via_auth(
    auth_id: str, db: ConnectionCompatibilityWrapper
) -> Optional[UserResponseSchema]:
    try:
        logger.info(f"Get user for auth_id {auth_id}")
        user = await get_user_by_auth_id(auth_id, db)
        return user
    except Exception as msg:
        logger.error(f"Error getting user for auth_id {auth_id}: {msg}")
        return None


# async def get_auth0_mappings_for_user(user_id: UUID, db):
#     try:
#         auth0_mapping = await get_auh0_mapping_by_user_id(user_id, db)
#         assert auth0_mapping is not None
#         return auth0_mapping
#     except Exception as msg:
#         raise msg
