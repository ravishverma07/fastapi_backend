from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from auth_module.authorization import get_auth_provider
from owner import schema
from owner.schema import (
    PropertyCreateSchema,
    PropertyFilterSchema,
    PropertyListResponseSchema,
    PropertyResponseSchema,
    PropertyUpdateSchema,
)
from owner.utils import (
    create_property_util,
    delete_property_util,
    get_property_util,
    list_properties_util,
    update_property_util,
)

router = APIRouter()


# Property Management APIs
@router.post(
    "/properties/",
    response_model=PropertyResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create Property",
    description="Create a new property listing",
)
async def create_property(
    property_data: PropertyCreateSchema,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Create a new property for the authenticated owner."""
    return await create_property_util(property_data, current_user.id)


@router.get(
    "/properties/{property_id}",
    response_model=PropertyResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Get Property by ID",
    description="Get a specific property by its ID",
)
async def get_property(
    property_id: UUID,
):
    """Get a property by ID (public endpoint)."""
    return await get_property_util(property_id)


@router.get(
    "/properties/",
    response_model=PropertyListResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="List Properties",
    description="Get a list of properties with filtering and pagination",
)
async def list_properties(
    filter_params: PropertyFilterSchema = Depends(),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
):
    """List properties with filtering and pagination (public endpoint)."""
    return await list_properties_util(filter_params, page, size)


@router.put(
    "/properties/{property_id}",
    response_model=PropertyResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Update Property",
    description="Update a property (owner only)",
)
async def update_property(
    property_id: UUID,
    property_data: PropertyUpdateSchema,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Update a property (owner only)."""
    return await update_property_util(property_id, property_data, current_user.id)


@router.delete(
    "/properties/{property_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete Property",
    description="Delete a property (owner only)",
)
async def delete_property(
    property_id: UUID,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Delete a property (owner only)."""
    return await delete_property_util(property_id, current_user.id)


# Rental Agreement APIs (keeping existing)
@router.post(
    "/rental-agreements/",
    response_model=schema.RentalAgreementSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_rental_agreement(agreement_data: schema.RentalAgreementSchema):
    return agreement_data
