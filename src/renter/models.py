from sqlalchemy import Column, DateTime, ForeignKey, Integer, Table
from sqlalchemy.dialects.postgresql import UUID

from database_service.base_models import default_required_fields, metadata_obj

renter_table = Table(
    "renters",
    metadata_obj,
    *default_required_fields(),  # This will include your default fields like id, created_at, updated_at, etc.
    Column(
        "user_id",
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "rented_property_id",
        UUID(as_uuid=True),
        ForeignKey("properties.id", ondelete="SET NULL"),
        nullable=True,
    ),
    Column("move_in_date", DateTime, nullable=True),
    Column("lease_duration_months", Integer, nullable=True),
)
