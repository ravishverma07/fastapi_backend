from typing import List, Optional

from sqlalchemy import insert, select

from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from renter.models import renter_table
from renter.schema import Renter, RenterCreate


async def create_renter(
    renter: RenterCreate, db: ConnectionCompatibilityWrapper
) -> Renter:
    query = insert(renter_table).values(**renter.dict())
    renter_id = await db.execute(query)
    return Renter(id=renter_id, **renter.dict())


async def get_renter_by_id(
    db: ConnectionCompatibilityWrapper, renter_id: int
) -> Optional[Renter]:
    query = select(renter_table).where(renter_table.c.id == renter_id)
    row = await db.fetch_one(query)

    if row is None:
        return None

    row_dict = row._mapping
    return Renter(
        id=row_dict["id"],
        user_id=row_dict["user_id"],
        rented_property_id=row_dict["rented_property_id"],
        move_in_date=row_dict["move_in_date"],
        lease_duration_months=row_dict["lease_duration_months"],
    )


async def get_renters(
    db: ConnectionCompatibilityWrapper, skip: int = 0, limit: int = 10
) -> List[Renter]:
    query = select(renter_table).offset(skip).limit(limit)
    rows = await db.fetch_all(query)

    renters = []
    for row in rows:
        row_dict = row._mapping
        renter = Renter(
            id=row_dict["id"],
            user_id=row_dict["user_id"],
            rented_property_id=row_dict["rented_property_id"],
            move_in_date=row_dict["move_in_date"],
            lease_duration_months=row_dict["lease_duration_months"],
        )
        renters.append(renter)

    return renters
