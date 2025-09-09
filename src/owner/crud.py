from typing import Dict, Optional
from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from owner.models import property_table, rental_agreement_table
from owner.schema import (
    PropertyCreateSchema,
    PropertyFilterSchema,
    PropertyResponseSchema,
    PropertyUpdateSchema,
    RentalAgreementSchema,
)


async def create_property(
    property_data: PropertyCreateSchema,
    owner_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> Optional[PropertyResponseSchema]:
    """Create a new property."""
    try:
        property_dict = property_data.model_dump()
        property_dict["owner_id"] = owner_id

        from datetime import datetime

        current_time = datetime.now()
        property_dict["created"] = current_time
        property_dict["updated"] = current_time

        result = insert(property_table).values(**property_dict)
        property_id = await db.execute(result)

        if property_id is None:
            return None

        return await get_property_by_id(property_id, db)

    except IntegrityError as e:
        await db.rollback()
        raise e


async def get_property_by_id(
    property_id: UUID, db: ConnectionCompatibilityWrapper
) -> Optional[PropertyResponseSchema]:
    """Get property by ID."""
    query = select(property_table).where(property_table.c.id == property_id)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return PropertyResponseSchema(**row_dict)


def _apply_property_filters(query, filter_params):
    """Helper function to apply filters to a query."""
    if filter_params.property_type:
        query = query.where(
            property_table.c.property_type == filter_params.property_type
        )

    if filter_params.availability_status:
        query = query.where(
            property_table.c.availability_status == filter_params.availability_status
        )

    if filter_params.city:
        query = query.where(property_table.c.city.ilike(f"%{filter_params.city}%"))

    if filter_params.state:
        query = query.where(property_table.c.state.ilike(f"%{filter_params.state}%"))

    if filter_params.country:
        query = query.where(
            property_table.c.country.ilike(f"%{filter_params.country}%")
        )

    if filter_params.price_min is not None:
        query = query.where(property_table.c.price >= filter_params.price_min)

    if filter_params.price_max is not None:
        query = query.where(property_table.c.price <= filter_params.price_max)

    if filter_params.bedrooms_min is not None:
        query = query.where(property_table.c.bedrooms >= filter_params.bedrooms_min)

    if filter_params.bathrooms_min is not None:
        query = query.where(property_table.c.bathrooms >= filter_params.bathrooms_min)

    if filter_params.property_size_min is not None:
        query = query.where(
            property_table.c.property_size >= filter_params.property_size_min
        )

    if filter_params.featured_listing is not None:
        query = query.where(
            property_table.c.featured_listing == filter_params.featured_listing
        )

    if filter_params.owner_id:
        query = query.where(property_table.c.owner_id == filter_params.owner_id)

    return query


async def list_properties(
    filter_params: PropertyFilterSchema,
    db: ConnectionCompatibilityWrapper,
    page: int = 1,
    size: int = 20,
) -> Dict:
    """List properties with filtering and pagination."""
    try:
        query = select(property_table)
        query = _apply_property_filters(query, filter_params)

        # Get total count
        count_query = select(property_table.c.id)
        count_query = _apply_property_filters(count_query, filter_params)
        total_rows = await db.fetch_all(count_query)
        total = len(total_rows)

        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size)

        # Execute the paginated query
        rows = await db.fetch_all(query)

        # Convert to response schemas
        properties = []
        for row in rows:
            row_dict = row._mapping
            properties.append(PropertyResponseSchema(**row_dict))

        return {"properties": properties, "total": total, "page": page, "size": size}
    except Exception as e:
        print(f"Debug: Error in list_properties: {str(e)}")
        print(f"Debug: Error type: {type(e)}")
        import traceback

        traceback.print_exc()
        raise e


async def update_property(
    property_id: UUID,
    property_data: PropertyUpdateSchema,
    owner_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> Optional[PropertyResponseSchema]:
    """Update a property."""
    try:
        # Check if property exists and belongs to owner
        existing_property = await get_property_by_id(property_id, db)
        if not existing_property:
            return None

        if existing_property.owner_id != owner_id:
            raise ValueError("Property does not belong to this owner")

        # Get only non-None values for update
        update_data = property_data.model_dump(exclude_unset=True)

        if not update_data:
            return existing_property

        # Set updated timestamp
        from datetime import datetime

        update_data["updated"] = datetime.now()

        # Update property
        update_query = (
            update(property_table)
            .where(property_table.c.id == property_id)
            .values(**update_data)
        )
        await db.execute(update_query)

        # Return updated property
        return await get_property_by_id(property_id, db)

    except Exception as e:
        await db.rollback()
        raise e


async def delete_property(
    property_id: UUID,
    owner_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> bool:
    """Delete a property."""
    try:
        # Check if property exists and belongs to owner
        existing_property = await get_property_by_id(property_id, db)
        if not existing_property:
            return False

        if existing_property.owner_id != owner_id:
            raise ValueError("Property does not belong to this owner")

        # Delete property
        delete_query = delete(property_table).where(property_table.c.id == property_id)
        result = await db.execute(delete_query)

        return result is not None

    except Exception as e:
        await db.rollback()
        raise e


async def create_rental_agreement(
    agreement_data: RentalAgreementSchema, db: ConnectionCompatibilityWrapper
):
    """Create a rental agreement."""
    result = insert(rental_agreement_table).values(**agreement_data.model_dump())
    agreement_id = await db.execute(result)
    return agreement_id


async def get_rental_agreement_by_id(
    agreement_id: UUID, db: ConnectionCompatibilityWrapper
):
    """Get rental agreement by ID."""
    query = select(rental_agreement_table).where(
        rental_agreement_table.c.id == agreement_id
    )
    row = await db.fetch_one(query)
    return row._mapping if row else None
