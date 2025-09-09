import enum
from datetime import datetime
from typing import List, Optional, Union
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from account.enums import AgentStatus, UserRole


# Base schemas for common fields
class BaseUserSchema(BaseModel):
    email: EmailStr
    name: str
    phone: str


class BaseResponseSchema(BaseModel):
    id: UUID
    created: Optional[datetime]
    updated: Optional[datetime]


class BaseAddressSchema(BaseModel):
    address: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Full address",
        examples=["123 Main Street, Apartment 4B"],
    )
    city: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="City name",
        examples=["Mumbai"],
    )
    state: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="State name",
        examples=["Maharashtra"],
    )
    country: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Country name",
        examples=["India"],
    )
    zipcode: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="ZIP/Postal code",
        examples=["400001"],
    )
    latitude: Optional[float] = Field(
        None,
        ge=-90,
        le=90,
        description="Latitude coordinate",
        examples=[19.0760],
    )
    longitude: Optional[float] = Field(
        None,
        ge=-180,
        le=180,
        description="Longitude coordinate",
        examples=[72.8777],
    )


class BaseAgentProfileSchema(BaseAddressSchema):
    phone_number: str = Field(
        ...,
        min_length=10,
        max_length=18,
        description="Phone number",
        examples=["+91-9876543210"],
    )
    pan_card: str = Field(
        ...,
        min_length=10,
        max_length=10,
        description="PAN card number (10 characters)",
        examples=["ABCDE1234F"],
    )
    aadhaar_card: Optional[str] = Field(
        None,
        min_length=12,
        max_length=12,
        description="Aadhaar card number (12 characters)",
        examples=["123456789012"],
    )


# User-related schemas
class CustomUserSchema(BaseUserSchema):
    password: str
    email_verified: Optional[bool] = False
    connection: Optional[str] = "Username-Password-Authentication"
    verify_email: Optional[bool] = False
    role: UserRole


class UserResponseSchema(BaseModel):
    id: UUID
    account_id: UUID
    user_role: Optional[enum.Enum]
    email: Optional[EmailStr]
    name: Optional[str]
    phone: Optional[str]
    owner_account_id: Optional[UUID] = None
    is_site_admin: bool = False
    is_developer: bool = False


class AllUserSchema(BaseModel):
    data: List[UserResponseSchema]


class RegisterUser(BaseModel):
    role: UserRole = UserRole.RENTER


class UpdateUserRoleSchema(BaseModel):
    role: UserRole


class UserSchemaID(RegisterUser):
    id: UUID


# Authentication schemas
class ResetPswdSchema(BaseModel):
    otp: str
    password: str
    confirm_password: str


class RefreshAccessTokenSchema(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expiration_time: str


class NewAccessSchema(BaseModel):
    new_access_token: str


class InfoSchema(BaseModel):
    message: str


class PasswordSchema(BaseModel):
    password: str
    updated_at: datetime


class UserDataSchema(BaseModel):
    id: str
    exp: Union[datetime, None] = None


class EmailUserSchema(BaseModel):
    email: EmailStr


class UserAuthMappingSchema(BaseModel):
    auth0_id: UUID
    user_id: UUID


# Agent Profile Schemas - using inheritance
class AgentProfileCreateSchema(BaseAgentProfileSchema):
    pass


class AgentProfileUpdateSchema(BaseModel):
    address: Optional[str] = Field(
        default=None, max_length=500, description="Full address", examples=[""]
    )
    city: Optional[str] = Field(
        default=None, max_length=100, description="City name", examples=[""]
    )
    state: Optional[str] = Field(
        default=None, max_length=100, description="State name", examples=[""]
    )
    country: Optional[str] = Field(
        default=None, max_length=100, description="Country name", examples=[""]
    )
    zipcode: Optional[str] = Field(
        default=None, max_length=20, description="ZIP/Postal code", examples=[""]
    )
    latitude: Optional[float] = Field(
        default=None, ge=-90, le=90, description="Latitude coordinate", examples=[None]
    )
    longitude: Optional[float] = Field(
        default=None,
        ge=-180,
        le=180,
        description="Longitude coordinate",
        examples=[None],
    )
    phone_number: Optional[str] = Field(
        default=None, max_length=18, description="Phone number", examples=[""]
    )
    pan_card: Optional[str] = Field(
        default=None,
        max_length=10,
        description="PAN card number (10 characters)",
        examples=[""],
    )
    aadhaar_card: Optional[str] = Field(
        default=None,
        max_length=12,
        description="Aadhaar card number (12 characters)",
        examples=[""],
    )


class AgentStatusUpdateSchema(BaseModel):
    status: AgentStatus = Field(..., description="New status for the agent profile")
    reason: Optional[str] = Field(
        None,
        max_length=500,
        description="Reason for status change (required for rejection/suspension)",
    )


class AgentProfileResponseSchema(BaseResponseSchema):
    user_id: UUID
    address: str
    city: str
    state: str
    country: str
    zipcode: str
    latitude: Optional[float]
    longitude: Optional[float]
    phone_number: str
    pan_card: str
    aadhaar_card: Optional[str]
    status: str
    profile_image_url: Optional[str]
