import random as r
from datetime import datetime, timedelta
from typing import List, Optional, Union
from uuid import UUID

from jose import jwt
from passlib.context import CryptContext
from sqlalchemy import delete, insert, or_, select, update

from account.enums import AgentStatus
from account.models import (
    account_user_table,
    agent_profile_table,
    auth0_mapping_table,
    user_table,
)
from account.schema import (
    AgentProfileCreateSchema,
    AgentProfileResponseSchema,
    AgentProfileUpdateSchema,
    AgentStatusUpdateSchema,
    AllUserSchema,
    EmailUserSchema,
    PasswordSchema,
    ResetPswdSchema,
    UpdateUserRoleSchema,
    UserAuthMappingSchema,
    UserDataSchema,
    UserResponseSchema,
    UserSchemaID,
)
from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from easy_rent.config import APPLICATION_SETTINGS

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_user_response_schema(row_dict) -> UserResponseSchema:
    """Helper function to create UserResponseSchema with all fields."""
    return UserResponseSchema(
        id=row_dict["id"],
        account_id=row_dict["account_id"],
        user_role=row_dict["user_role"],
        email=row_dict["email"],
        name=row_dict["name"],
        phone=row_dict["phone"],
        owner_account_id=row_dict["owner_account_id"],
        is_site_admin=row_dict["is_site_admin"],
        is_developer=row_dict["is_developer"],
    )


async def get_user_by_name(
    name: str, db: ConnectionCompatibilityWrapper
) -> Optional[UserResponseSchema]:
    query = select(user_table).where(user_table.c.name == name)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return create_user_response_schema(row_dict)


async def save_register_user(
    user_input_schema: dict,
    db: ConnectionCompatibilityWrapper,
) -> Optional[UserSchemaID]:
    result = insert(user_table).values(**user_input_schema)
    user_id = await db.execute(result)
    if user_id is None:
        return None
    return UserSchemaID(**user_input_schema, id=user_id)


async def save_register_account_user(
    user_input_schema: dict,
    db: ConnectionCompatibilityWrapper,
):
    result = insert(account_user_table).values(**user_input_schema)
    user_id = await db.execute(result)
    if user_id is None:
        return None
    return user_id


async def save_register_auth0mapping_user(
    user_input_schema: dict,
    db: ConnectionCompatibilityWrapper,
) -> Optional[UserSchemaID]:
    result = insert(auth0_mapping_table).values(**user_input_schema)
    user_id = await db.execute(result)
    if user_id is None:
        return None
    return UserSchemaID(**user_input_schema, id=user_id)


async def update_user_on_account_user(
    update_user_schema: dict, id: UUID, db: ConnectionCompatibilityWrapper
):
    update_user_schema["updated"] = datetime.now()
    update_query = (
        update(account_user_table)
        .where(account_user_table.c.id == id)
        .values(**update_user_schema)
    )
    await db.execute(update_query)


async def get_user_by_email(
    db: ConnectionCompatibilityWrapper, email: Optional[str]
) -> Optional[UserResponseSchema]:
    query = select(user_table).where(user_table.c.email == email)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return create_user_response_schema(row_dict)


async def is_user_exists(
    db: ConnectionCompatibilityWrapper, email: Optional[str], auth_id: Optional[str]
) -> bool:
    query = (
        select(user_table, auth0_mapping_table)
        .outerjoin(
            auth0_mapping_table, user_table.c.id == auth0_mapping_table.c.user_id
        )
        .filter(
            or_(user_table.c.email == email, auth0_mapping_table.c.auth0_id == auth_id)
        )
    )
    row = await db.fetch_one(query)

    return row is not None


async def get_user_by_id(
    db: ConnectionCompatibilityWrapper, user_id: UUID
) -> Optional[UserResponseSchema]:
    query = (
        select(user_table, account_user_table)
        .outerjoin(account_user_table, user_table.c.id == account_user_table.c.user_id)
        .filter(user_table.c.id == user_id)
    )
    row = await db.fetch_one(query)
    if row is None:
        return None
    row_dict = row._mapping
    return create_user_response_schema(row_dict)


async def get_user_by_auth_id(
    auth_id: str, db: ConnectionCompatibilityWrapper
) -> Optional[UserResponseSchema]:
    query = (
        select(user_table, account_user_table)
        .outerjoin(account_user_table, user_table.c.id == account_user_table.c.user_id)
        .outerjoin(
            auth0_mapping_table, user_table.c.id == auth0_mapping_table.c.user_id
        )
        .where(auth0_mapping_table.c.auth0_id == auth_id)
    )
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return create_user_response_schema(row_dict)


async def get_auh0_mapping_by_user_id(
    user_id: UUID, db: ConnectionCompatibilityWrapper
) -> Optional[UserAuthMappingSchema]:
    query = select(auth0_mapping_table).where(auth0_mapping_table.c.user_id == user_id)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return UserAuthMappingSchema(
        auth0_id=row_dict["auth0_id"],
        user_id=row_dict["user_id"],
    )


async def delete_auh0_mapping_by_user_id(
    user_id: UUID, db: ConnectionCompatibilityWrapper
):
    query = delete(auth0_mapping_table).where(auth0_mapping_table.c.user_id == user_id)
    await db._execute(query)


async def delete_account_by_user_id(user_id: UUID, db: ConnectionCompatibilityWrapper):
    query = delete(account_user_table).where(account_user_table.c.user_id == user_id)
    await db._execute(query)


async def delete_user_by_user_id(user_id: UUID, db: ConnectionCompatibilityWrapper):
    query = delete(user_table).where(user_table.c.id == user_id)
    await db._execute(query)


async def get_account_by_user_id(
    db: ConnectionCompatibilityWrapper, user_id: UUID
) -> Optional[UserResponseSchema]:
    query = select(account_user_table).where(account_user_table.c.user_id == user_id)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return UserResponseSchema(
        id=row_dict["id"],
        account_id=row_dict["account_id"],
        user_role=row_dict["user_role"],
        email=row_dict["email"],
        name=row_dict["name"],
        phone=row_dict["phone"],
        owner_account_id=row_dict["owner_account_id"],
        is_site_admin=row_dict["is_site_admin"],
        is_developer=row_dict["is_developer"],
    )


async def get_users(
    db: ConnectionCompatibilityWrapper, current_user: UserResponseSchema
) -> AllUserSchema:
    query = (
        select(user_table, account_user_table)
        .outerjoin(account_user_table, user_table.c.id == account_user_table.c.user_id)
        .where(user_table.c.id != current_user.id)
    )
    # if current_user.user_role == UserRole.OWNER:  # type: ignore
    #     query = query.where(user_table.c.owner_account_id == current_user.account_id)  # type: ignore
    # else:
    #     query = query.where(
    #         user_table.c.owner_account_id == current_user.owner_account_id
    #     ).where(user_table.c.owner_account_id.isnot(None))

    rows = await db.fetch_all(query)
    user_list = []
    for row in rows:
        row_dict = row._mapping
        user = UserResponseSchema(
            id=row_dict["id"],
            account_id=row_dict["account_id"],
            user_role=row_dict["user_role"],
            email=row_dict["email"],
            name=row_dict["name"],
            phone=row_dict["phone"],
            owner_account_id=row_dict["owner_account_id"],
            is_site_admin=row_dict["is_site_admin"],
            is_developer=row_dict["is_developer"],
        )
        user_list.append(user)
    return AllUserSchema(data=user_list)


async def verify_password(
    plain_password: Optional[str], hashed_password: Optional[str]
) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


async def otp_generator() -> str:
    one_time_password = ""
    for number in range(4):
        one_time_password += str(r.randint(1, 9))
    return one_time_password


async def validate_password(request_data: ResetPswdSchema) -> bool:
    return request_data.password == request_data.confirm_password


async def update_password(
    payload: PasswordSchema,
    model,
    email: EmailUserSchema,
    db: ConnectionCompatibilityWrapper,
) -> bool:
    try:
        user_email = email.email
        statement = (
            update(model).where(model.c.email == user_email).values(**payload.dict())
        )
        result = await db.execute(statement)
        if result.rowcount == 0:  # type: ignore
            return False
        return True
    except Exception:
        await db.rollback()
        return False


async def delete_auth0_mapping_by_auth0_id(
    auth0_id: str, db: ConnectionCompatibilityWrapper
) -> None:
    query = delete(auth0_mapping_table).where(
        auth0_mapping_table.c.auth0_id == auth0_id
    )
    await db.execute(query)
    await db.commit()


async def create_access_token(
    user_data: UserDataSchema, expires_delta: Union[timedelta, None] = None
) -> Optional[str]:
    if expires_delta is None:
        expire = datetime.utcnow() + timedelta(minutes=30)
    else:
        expire = datetime.utcnow() + expires_delta
    user_data.exp = expire
    to_encode = {"id": user_data.id, "exp": user_data.exp}
    encoded_jwt = jwt.encode(
        to_encode,
        APPLICATION_SETTINGS.secret_key,
        algorithm=APPLICATION_SETTINGS.algorithm,
    )
    return encoded_jwt


async def create_refresh_token(email: EmailUserSchema) -> str:
    to_encode = {"email": email.email}
    encoded_jwt = jwt.encode(
        to_encode,
        APPLICATION_SETTINGS.secret_key,
        algorithm=APPLICATION_SETTINGS.secret_key,
    )
    return encoded_jwt


# Agent Profile CRUD Operations
async def create_agent_profile(
    user_id: UUID,
    profile_data: AgentProfileCreateSchema,
    db: ConnectionCompatibilityWrapper,
    profile_image_url: Optional[str] = None,
) -> Optional[AgentProfileResponseSchema]:
    """Create a new agent profile for a user."""
    profile_dict = profile_data.dict()
    profile_dict["user_id"] = user_id
    profile_dict["status"] = AgentStatus.PENDING.value  # Default status is PENDING

    # Add image URL if provided
    if profile_image_url:
        profile_dict["profile_image_url"] = profile_image_url

    result = insert(agent_profile_table).values(**profile_dict)
    profile_id = await db.execute(result)

    if profile_id is None:
        return None

    return await get_agent_profile_by_id(profile_id, db)


async def get_agent_profile_by_id(
    profile_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> Optional[AgentProfileResponseSchema]:
    """Get agent profile by profile ID."""
    query = select(agent_profile_table).where(agent_profile_table.c.id == profile_id)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return AgentProfileResponseSchema(
        id=row_dict["id"],
        user_id=row_dict["user_id"],
        address=row_dict["address"],
        city=row_dict["city"],
        state=row_dict["state"],
        country=row_dict["country"],
        zipcode=row_dict["zipcode"],
        latitude=row_dict["latitude"],
        longitude=row_dict["longitude"],
        phone_number=row_dict["phone_number"],
        pan_card=row_dict["pan_card"],
        aadhaar_card=row_dict["aadhaar_card"],
        status=row_dict["status"],
        profile_image_url=row_dict["profile_image_url"],
        created=row_dict["created"],
        updated=row_dict["updated"],
    )


async def get_agent_profile_by_user_id(
    user_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> Optional[AgentProfileResponseSchema]:
    """Get agent profile by user ID."""
    query = select(agent_profile_table).where(agent_profile_table.c.user_id == user_id)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return AgentProfileResponseSchema(
        id=row_dict["id"],
        user_id=row_dict["user_id"],
        address=row_dict["address"],
        city=row_dict["city"],
        state=row_dict["state"],
        country=row_dict["country"],
        zipcode=row_dict["zipcode"],
        latitude=row_dict["latitude"],
        longitude=row_dict["longitude"],
        phone_number=row_dict["phone_number"],
        pan_card=row_dict["pan_card"],
        aadhaar_card=row_dict["aadhaar_card"],
        status=row_dict["status"],
        profile_image_url=row_dict["profile_image_url"],
        created=row_dict["created"],
        updated=row_dict["updated"],
    )


async def update_agent_profile(
    user_id: UUID,
    profile_data: AgentProfileUpdateSchema,
    db: ConnectionCompatibilityWrapper,
) -> Optional[AgentProfileResponseSchema]:
    """Update agent profile for a user."""
    update_data = profile_data.dict(exclude_unset=True)

    # Filter out None values and empty strings
    update_data = {
        keys: values
        for keys, values in update_data.items()
        if values is not None and values != ""
    }

    if not update_data:
        return None

    # Validate minimum lengths for non-empty values
    if "phone_number" in update_data and len(update_data["phone_number"]) < 10:
        raise ValueError("Phone number must be at least 10 characters")
    if "pan_card" in update_data and len(update_data["pan_card"]) < 10:
        raise ValueError("PAN card must be exactly 10 characters")
    if "aadhaar_card" in update_data and len(update_data["aadhaar_card"]) < 12:
        raise ValueError("Aadhaar card must be exactly 12 characters")
    if "address" in update_data and len(update_data["address"]) < 1:
        raise ValueError("Address must not be empty")
    if "city" in update_data and len(update_data["city"]) < 1:
        raise ValueError("City must not be empty")
    if "state" in update_data and len(update_data["state"]) < 1:
        raise ValueError("State must not be empty")
    if "country" in update_data and len(update_data["country"]) < 1:
        raise ValueError("Country must not be empty")
    if "zipcode" in update_data and len(update_data["zipcode"]) < 1:
        raise ValueError("ZIP code must not be empty")

    if update_data:
        update_data["updated"] = datetime.now()

        update_query = (
            update(agent_profile_table)
            .where(agent_profile_table.c.user_id == user_id)
            .values(**update_data)
        )
        await db.execute(update_query)

    return await get_agent_profile_by_user_id(user_id, db)


async def update_agent_status(
    user_id: UUID,
    status_data: AgentStatusUpdateSchema,
    db: ConnectionCompatibilityWrapper,
) -> Optional[AgentProfileResponseSchema]:
    """Update agent profile status (admin only)"""
    update_data = {"status": status_data.status.value, "updated": datetime.now()}

    update_query = (
        update(agent_profile_table)
        .where(agent_profile_table.c.user_id == user_id)
        .values(**update_data)
    )
    await db.execute(update_query)

    return await get_agent_profile_by_user_id(user_id, db)


async def delete_agent_profile(
    user_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> bool:
    """Delete agent profile for a user."""
    delete_query = delete(agent_profile_table).where(
        agent_profile_table.c.user_id == user_id
    )
    result = await db._execute(delete_query)
    if hasattr(result, "rowcount"):
        return result.rowcount > 0
    else:
        return True


async def check_agent_profile_exists(
    user_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> bool:
    """Check if agent profile exists for a user."""
    query = select(agent_profile_table.c.id).where(
        agent_profile_table.c.user_id == user_id
    )
    row = await db.fetch_one(query)
    return row is not None


async def get_all_agent_profiles(
    db: ConnectionCompatibilityWrapper, status: Optional[AgentStatus] = None
) -> List[AgentProfileResponseSchema]:
    """Get all agent profiles, optionally filtered by status."""
    query = select(agent_profile_table)
    if status:
        query = query.where(agent_profile_table.c.status == status.value)

    rows = await db.fetch_all(query)
    profiles = []
    for row in rows:
        row_dict = row._mapping
        profile = AgentProfileResponseSchema(
            id=row_dict["id"],
            user_id=row_dict["user_id"],
            address=row_dict["address"],
            city=row_dict["city"],
            state=row_dict["state"],
            country=row_dict["country"],
            zipcode=row_dict["zipcode"],
            latitude=row_dict["latitude"],
            longitude=row_dict["longitude"],
            phone_number=row_dict["phone_number"],
            pan_card=row_dict["pan_card"],
            aadhaar_card=row_dict["aadhaar_card"],
            status=row_dict["status"],
            profile_image_url=row_dict["profile_image_url"],
            created=row_dict["created"],
            updated=row_dict["updated"],
        )
        profiles.append(profile)

    return profiles


async def update_user_role(
    user_id: UUID,
    payload: UpdateUserRoleSchema,
    db: ConnectionCompatibilityWrapper,
) -> bool:
    update_query = (
        update(account_user_table)
        .where(account_user_table.c.user_id == user_id)
        .values(user_role=payload.role, updated=datetime.now())
    )
    await db._execute(update_query)
    return True
