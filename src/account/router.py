import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError

from account import schema
from account.utils import (
    create_user,
    delete_user,
    get_all_users,
    get_user_by_user_id,
    update_user_role_for_user,
)
from auth_module.authorization import Auth0AuthProvider, get_auth_provider
from auth_module.dependencies import Auth0JWT

router: APIRouter = APIRouter()

# User APIs
logger = logging.getLogger(__name__)


@router.post(
    "/", response_model=schema.UserResponseSchema, status_code=status.HTTP_201_CREATED
)
async def create_new_user(
    user_data: schema.RegisterUser,
    token: Auth0JWT = Depends(Auth0AuthProvider.get_validated_auth0_jwt),
):
    logger.info("Got new rgister user request")
    try:
        if token.email is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing `Email`",
            )

        logger.info(f"Registring new user {token.email}")

        return await create_user(token, user_data.role)
    except IntegrityError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get("/", response_model=schema.AllUserSchema, status_code=status.HTTP_200_OK)
async def all_users(
    current_user=Depends(get_auth_provider().get_current_user),
):
    all_users = await get_all_users(current_user)
    return all_users


@router.get(
    "/me", response_model=schema.UserResponseSchema, status_code=status.HTTP_200_OK
)
async def logged_in_user(current_user=Depends(get_auth_provider().get_current_user)):
    return current_user


@router.get(
    "/{user_id}",
    response_model=schema.UserResponseSchema,
    status_code=status.HTTP_200_OK,
)
async def get_user(
    user_id: UUID,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Get user by ID."""
    logger.info(f"Getting user {user_id}")
    user = await get_user_by_user_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_user_by_id(
    user_id: UUID,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Delete user by ID."""
    logger.info(f"Deleting user {user_id}")
    await delete_user(user_id)


# Testing api
@router.put(
    "/{user_id}/role",
    response_model=schema.InfoSchema,
    status_code=status.HTTP_200_OK,
    summary="Update User Role",
    description="Update the role of a user (accessible to all users)",
)
async def update_user_role(
    user_id: UUID,
    role_data: schema.UpdateUserRoleSchema,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Update user role."""
    logger.info(f"Updating role for user {user_id} to {role_data.role}")
    result = await update_user_role_for_user(user_id, role_data, current_user)
    return result
