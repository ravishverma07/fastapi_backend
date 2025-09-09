from fastapi import HTTPException, status
from sqlalchemy import select

from account.models import account_user_table, user_table
from account.schema import UserResponseSchema
from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from easy_rent.status_messages import response_status


async def return_user_data(
    user_id: str, db: ConnectionCompatibilityWrapper
) -> UserResponseSchema:
    query = (
        select(
            user_table.c.id.label("user_id"),
            user_table.c.email,
            user_table.c.name,
            user_table.c.phone,
            user_table.c.owner_account_id,
            user_table.c.is_site_admin,
            user_table.c.is_developer,
            account_user_table.c.account_id,
            account_user_table.c.user_role,
        )
        .outerjoin(account_user_table, user_table.c.id == account_user_table.c.user_id)
        .filter(user_table.c.id == user_id)
    )

    # Fetch the result using mappings()
    row = await db.fetch_one(query)

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=response_status.INVALID_USER_ID,
        )

    # Safely access the data using the mappings
    row_dict = row._mapping

    return UserResponseSchema(
        id=row_dict["user_id"],
        account_id=row_dict["account_id"],
        user_role=row_dict["user_role"],
        email=row_dict["email"],
        name=row_dict["name"],
        phone=row_dict["phone"],
        owner_account_id=row_dict["owner_account_id"],
        is_site_admin=row_dict["is_site_admin"],
        is_developer=row_dict["is_developer"],
    )
