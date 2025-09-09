from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from owner.models import PriceTerm, PropertyStatus, PropertyType


# Base Property Schema with common fields
class BasePropertySchema(BaseModel):
    property_type: PropertyType = Field(..., description="Type of property")
    availability_status: PropertyStatus = Field(
        PropertyStatus.available, description="Current availability status"
    )
    property_title: str = Field(
        ..., min_length=1, max_length=200, description="Property title"
    )

    # Address fields
    street_address: str = Field(
        ..., min_length=1, max_length=255, description="Street address"
    )
    city: str = Field(..., min_length=1, max_length=100, description="City")
    state: str = Field(..., min_length=1, max_length=100, description="State")
    zip_code: str = Field(..., min_length=1, max_length=20, description="ZIP code")
    country: str = Field(..., min_length=1, max_length=100, description="Country")

    # Property details
    property_size: int = Field(..., gt=0, description="Property size in square feet")
    year_built: Optional[int] = Field(None, gt=1800, le=2030, description="Year built")
    bedrooms: int = Field(..., ge=0, description="Number of bedrooms")
    bathrooms: int = Field(..., ge=0, description="Number of bathrooms")

    # Pricing
    price: float = Field(..., gt=0, description="Property price")
    price_term: PriceTerm = Field(
        PriceTerm.per_month, description="Price term (per month, week, etc.)"
    )
    security_deposit: Optional[float] = Field(
        None, ge=0, description="Security deposit amount"
    )
    additional_fees: Optional[float] = Field(None, ge=0, description="Additional fees")
    fee_description: Optional[str] = Field(
        None, max_length=500, description="Description of additional fees"
    )

    # Availability
    available_from: Optional[date] = Field(
        None, description="Date from when property is available"
    )
    lease_terms: Optional[str] = Field(None, max_length=1000, description="Lease terms")

    # Amenities
    amenities: Optional[List[str]] = Field(None, description="List of basic amenities")
    additional_amenities: Optional[List[str]] = Field(
        None, description="List of additional amenities"
    )
    property_description: Optional[str] = Field(
        None, max_length=2000, description="Property description"
    )
    property_photos: Optional[List[str]] = Field(
        None, description="List of property photo URLs"
    )

    # Listing options
    featured_listing: bool = Field(
        False, description="Whether this is a featured listing"
    )
    hide_address: bool = Field(False, description="Whether to hide the address")

    # Contact information
    contact_name: str = Field(
        ..., min_length=1, max_length=100, description="Contact person name"
    )
    contact_phone: str = Field(
        ..., min_length=1, max_length=20, description="Contact phone number"
    )
    contact_email: EmailStr = Field(..., description="Contact email address")


# Schema for creating a new property
class PropertyCreateSchema(BasePropertySchema):
    pass


# Schema for updating a property
class PropertyUpdateSchema(BaseModel):
    property_type: Optional[PropertyType] = None
    availability_status: Optional[PropertyStatus] = None
    property_title: Optional[str] = Field(None, min_length=1, max_length=200)
    street_address: Optional[str] = Field(None, min_length=1, max_length=255)
    city: Optional[str] = Field(None, min_length=1, max_length=100)
    state: Optional[str] = Field(None, min_length=1, max_length=100)
    zip_code: Optional[str] = Field(None, min_length=1, max_length=20)
    country: Optional[str] = Field(None, min_length=1, max_length=100)
    property_size: Optional[int] = Field(None, gt=0)
    year_built: Optional[int] = Field(None, gt=1800, le=2030)
    bedrooms: Optional[int] = Field(None, ge=0)
    bathrooms: Optional[int] = Field(None, ge=0)
    price: Optional[float] = Field(None, gt=0)
    price_term: Optional[PriceTerm] = None
    security_deposit: Optional[float] = Field(None, ge=0)
    additional_fees: Optional[float] = Field(None, ge=0)
    fee_description: Optional[str] = Field(None, max_length=500)
    available_from: Optional[date] = None
    lease_terms: Optional[str] = Field(None, max_length=1000)
    amenities: Optional[List[str]] = None
    additional_amenities: Optional[List[str]] = None
    property_description: Optional[str] = Field(None, max_length=2000)
    property_photos: Optional[List[str]] = None
    featured_listing: Optional[bool] = None
    hide_address: Optional[bool] = None
    contact_name: Optional[str] = Field(None, min_length=1, max_length=100)
    contact_phone: Optional[str] = Field(None, min_length=1, max_length=20)
    contact_email: Optional[EmailStr] = None


# Schema for property response
class PropertyResponseSchema(BasePropertySchema):
    id: UUID
    owner_id: UUID
    is_verified: bool
    created: Optional[datetime] = None
    updated: Optional[datetime] = None


# Schema for property list response
class PropertyListResponseSchema(BaseModel):
    properties: List[PropertyResponseSchema]
    total: int
    page: int
    size: int


# Property filter schema for searching
class PropertyFilterSchema(BaseModel):
    property_type: Optional[PropertyType] = None
    availability_status: Optional[PropertyStatus] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    price_min: Optional[float] = Field(None, ge=0)
    price_max: Optional[float] = Field(None, ge=0)
    bedrooms_min: Optional[int] = Field(None, ge=0)
    bathrooms_min: Optional[int] = Field(None, ge=0)
    property_size_min: Optional[int] = Field(None, ge=0)
    featured_listing: Optional[bool] = None
    owner_id: Optional[UUID] = None


# Rental Agreement Schemas (keeping existing)
class RentalAgreementSchema(BaseModel):
    id: Optional[UUID]
    property_id: UUID
    renter_id: UUID
    start_date: datetime
    end_date: datetime
    amount: float
    agreement_terms: Optional[str]
