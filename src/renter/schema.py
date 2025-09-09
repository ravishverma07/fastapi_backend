from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class RenterBase(BaseModel):
    user_id: int
    rented_property_id: Optional[int] = None
    move_in_date: Optional[datetime] = None
    lease_duration_months: Optional[int] = None


class RenterCreate(RenterBase):
    pass


class Renter(RenterBase):
    id: int

    class Config:
        from_attributes = True
