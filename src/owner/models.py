import enum

from sqlalchemy import (
    ARRAY,
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID

from database_service.base_models import default_required_fields, metadata_obj


class PropertyStatus(enum.Enum):
    available = "available"
    rented = "rented"
    under_maintenance = "under_maintenance"
    sold = "sold"


class PropertyType(enum.Enum):
    apartment = "apartment"
    house = "house"
    villa = "villa"
    studio = "studio"
    penthouse = "penthouse"
    townhouse = "townhouse"
    duplex = "duplex"
    other = "other"


class PriceTerm(enum.Enum):
    per_month = "per_month"
    per_week = "per_week"
    per_day = "per_day"
    per_year = "per_year"


property_table = Table(
    "properties",
    metadata_obj,
    *default_required_fields(),
    # Basic Property Information
    Column("property_type", Enum(PropertyType), nullable=False),
    Column(
        "availability_status", Enum(PropertyStatus), default=PropertyStatus.available
    ),
    Column("property_title", String(200), nullable=False),
    # Address Information
    Column("street_address", String(255), nullable=False),
    Column("city", String(100), nullable=False),
    Column("state", String(100), nullable=False),
    Column("zip_code", String(20), nullable=False),
    Column("country", String(100), nullable=False),
    # Property Details
    Column("property_size", Integer, nullable=False),  # in sq ft
    Column("year_built", Integer, nullable=True),
    Column("bedrooms", Integer, nullable=False),
    Column("bathrooms", Integer, nullable=False),
    # Pricing Information
    Column("price", Float, nullable=False),
    Column("price_term", Enum(PriceTerm), default=PriceTerm.per_month),
    Column("security_deposit", Float, nullable=True),
    Column("additional_fees", Float, nullable=True),
    Column("fee_description", Text, nullable=True),
    # Availability and Terms
    Column("available_from", Date, nullable=True),
    Column("lease_terms", Text, nullable=True),
    # Amenities and Features
    Column("amenities", ARRAY(String), nullable=True),  # List of basic amenities
    Column(
        "additional_amenities", ARRAY(String), nullable=True
    ),  # List of additional amenities
    Column("property_description", Text, nullable=True),
    Column("property_photos", ARRAY(String), nullable=True),  # List of image URLs
    # Listing Options
    Column("featured_listing", Boolean, default=False),
    Column("hide_address", Boolean, default=False),
    # Contact Information
    Column("contact_name", String(100), nullable=False),
    Column("contact_phone", String(20), nullable=False),
    Column("contact_email", String(255), nullable=False),
    # Owner Relationship
    Column(
        "owner_id",
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("is_verified", Boolean, default=False),
)


rental_agreement_table = Table(
    "rental_agreements",
    metadata_obj,
    *default_required_fields(),
    Column(
        "property_id",
        UUID(as_uuid=True),
        ForeignKey("properties.id", ondelete="CASCADE"),
    ),
    Column("renter_id", UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")),
    Column("start_date", DateTime, nullable=False),
    Column("end_date", DateTime, nullable=False),
    Column("amount", Float, nullable=False),
    Column("agreement_terms", String(1000), nullable=True),
)
