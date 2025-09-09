from typing import List

from fastapi import APIRouter, Depends

from auth_module.authorization import get_auth_provider
from renter.schema import Renter, RenterCreate
from renter.utils import create_renter_in_db, fetch_renter_by_id, fetch_renters

router = APIRouter()


@router.post("/renters/", response_model=Renter)
async def create_renter_route(
    renter: RenterCreate, current_user=Depends(get_auth_provider().get_current_user)
):
    return await create_renter_in_db(renter_data=renter)


@router.get("/renters/{renter_id}", response_model=Renter)
async def get_renter_by_id_route(
    renter_id: int, current_user=Depends(get_auth_provider().get_current_user)
):
    return await fetch_renter_by_id(renter_id=renter_id)


@router.get("/renters/", response_model=List[Renter])
async def get_renters_route(
    skip: int = 0,
    limit: int = 10,
    current_user=Depends(get_auth_provider().get_current_user),
):
    return await fetch_renters(skip=skip, limit=limit)
