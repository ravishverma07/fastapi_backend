from typing import Dict
from uuid import UUID

from fastapi import HTTPException, status

from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from easy_rent.dependencies import database_connect
from owner.crud import (
    create_property,
    delete_property,
    get_property_by_id,
    list_properties,
    update_property,
)
from owner.schema import (
    PropertyCreateSchema,
    PropertyFilterSchema,
    PropertyListResponseSchema,
    PropertyResponseSchema,
    PropertyUpdateSchema,
)


@database_connect
async def create_property_util(
    property_data: PropertyCreateSchema,
    owner_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> PropertyResponseSchema:
    """Create a new property for an owner."""
    try:
        property_obj = await create_property(property_data, owner_id, db)
        if property_obj is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create property",
            )
        return property_obj
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating property: {str(e)}",
        )


@database_connect
async def get_property_util(
    property_id: UUID, db: ConnectionCompatibilityWrapper
) -> PropertyResponseSchema:
    """Get a property by ID."""
    try:
        property_obj = await get_property_by_id(property_id, db)
        if property_obj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )
        return property_obj
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving property: {str(e)}",
        )


@database_connect
async def list_properties_util(
    filter_params: PropertyFilterSchema,
    db: ConnectionCompatibilityWrapper,
    page: int = 1,
    size: int = 20,
) -> PropertyListResponseSchema:
    """List properties with filtering and pagination."""
    try:
        result = await list_properties(filter_params, db, page, size)
        return PropertyListResponseSchema(**result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing properties: {str(e)}",
        )


@database_connect
async def update_property_util(
    property_id: UUID,
    property_data: PropertyUpdateSchema,
    owner_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> PropertyResponseSchema:
    """Update a property for an owner."""
    try:
        property_obj = await update_property(property_id, property_data, owner_id, db)
        if property_obj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )
        return property_obj
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating property: {str(e)}",
        )


@database_connect
async def delete_property_util(
    property_id: UUID,
    owner_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> Dict[str, str]:
    """Delete a property for an owner."""
    try:
        success = await delete_property(property_id, owner_id, db)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )
        return {"message": "Property deleted successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting property: {str(e)}",
        )
