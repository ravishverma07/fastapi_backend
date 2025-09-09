from sqlalchemy import Boolean, Column, Enum, Float, ForeignKey, String, Table, Text
from sqlalchemy.dialects.postgresql import UUID

from account.enums import UserRole
from database_service.base_models import default_required_fields, metadata_obj

user_table = Table(
    "users",
    metadata_obj,
    *default_required_fields(),
    Column("email", String(255), nullable=False),
    Column("name", String(50), nullable=False),
    Column("phone", String(18), nullable=True),
    Column("owner_account_id", UUID(as_uuid=True), nullable=True),
    Column("is_site_admin", Boolean, unique=False, default=False),
    Column("is_developer", Boolean, unique=False, default=False),
)


account_user_table = Table(
    "account_user",
    metadata_obj,
    *default_required_fields(),
    Column("account_id", UUID(as_uuid=True), nullable=True),
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")),
    Column("user_role", Enum(UserRole)),
)

auth0_mapping_table = Table(
    "auth0_mapping",
    metadata_obj,
    *default_required_fields(),
    Column("auth0_id", String(255), nullable=False),
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")),
)

# Separate Agent Profile Table
agent_profile_table = Table(
    "agent_profile",
    metadata_obj,
    *default_required_fields(),
    Column(
        "user_id",
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    ),
    Column("address", Text, nullable=False),
    Column("city", String(100), nullable=False),
    Column("state", String(100), nullable=False),
    Column("country", String(100), nullable=False),
    Column("zipcode", String(20), nullable=False),
    Column("latitude", Float, nullable=True),
    Column("longitude", Float, nullable=True),
    Column("phone_number", String(18), nullable=False),
    Column("pan_card", String(10), nullable=False),
    Column("aadhaar_card", String(12), nullable=True),
    Column("status", String(20), nullable=False, default="PENDING"),
    Column("profile_image_url", String(500), nullable=True),
)
