from typing import Optional

from fastapi import HTTPException, status

from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from easy_rent.dependencies import database_connect

# Importing CRUD functions
from renter.crud import create_renter, get_renter_by_id, get_renters
from renter.schema import Renter, RenterCreate


# Example function with database_connect decorator
@database_connect
async def create_renter_in_db(
    renter_data: RenterCreate, db: ConnectionCompatibilityWrapper
) -> Renter:
    try:
        renter = await create_renter(db=db, renter=renter_data)
        return renter
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@database_connect
async def fetch_renter_by_id(
    renter_id: int, db: ConnectionCompatibilityWrapper
) -> Optional[Renter]:
    try:
        renter = await get_renter_by_id(db=db, renter_id=renter_id)
        if not renter:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Renter not found."
            )
        return renter
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@database_connect
async def fetch_renters(
    db: ConnectionCompatibilityWrapper, skip: int = 0, limit: int = 10
):
    try:
        renters = await get_renters(db=db, skip=skip, limit=limit)
        return renters
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )
