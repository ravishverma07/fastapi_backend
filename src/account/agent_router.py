import logging
from typing import List, Optional
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from account import schema
from account.enums import AgentStatus
from account.utils import (
    create_agent_profile_for_user,
    delete_agent_profile_for_user,
    get_agent_profile_by_user,
    get_all_agent_profiles_for_admin,
    send_agent_status_email_task,
    send_welcome_email_task,
    update_agent_profile_for_user,
    update_agent_status_for_user,
)
from auth_module.authorization import get_auth_provider
from image_upload.service import image_upload_service

router: APIRouter = APIRouter()

# Agent Profile APIs
logger = logging.getLogger(__name__)


@router.post(
    "/",
    response_model=schema.AgentProfileResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create Agent Profile",
    description="Create a new agent profile for the authenticated user with optional profile image",
)
async def create_agent_profile(
    address: str = Form(..., description="Full address"),
    city: str = Form(..., description="City name"),
    state: str = Form(..., description="State name"),
    country: str = Form(..., description="Country name"),
    zipcode: str = Form(..., description="ZIP/Postal code"),
    latitude: Optional[float] = Form(None, description="Latitude coordinate"),
    longitude: Optional[float] = Form(None, description="Longitude coordinate"),
    phone_number: str = Form(..., description="Phone number"),
    pan_card: str = Form(..., description="PAN card number"),
    aadhaar_card: Optional[str] = Form(None, description="Aadhaar card number"),
    profile_image: Optional[UploadFile] = File(None, description="Profile image file"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Create agent profile for the authenticated user with optional profile image."""
    logger.info(f"Creating agent profile for user {current_user.id}")
    print(
        f"Creating agent profile for user-------------------------- {current_user.id}"
    )
    # Handle image upload if provided
    profile_image_url = None
    if profile_image:
        try:
            image_result = await image_upload_service.upload_image(profile_image)
            profile_image_url = image_result["url"]
            logger.info(
                f"Profile image uploaded for user {current_user.id}: {image_result['filename']}"
            )
        except Exception as e:
            logger.error(
                f"Failed to upload profile image for user {current_user.id}: {str(e)}"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to upload profile image: {str(e)}",
            )

    # Create profile data
    profile_data = schema.AgentProfileCreateSchema(
        address=address,
        city=city,
        state=state,
        country=country,
        zipcode=zipcode,
        latitude=latitude,
        longitude=longitude,
        phone_number=phone_number,
        pan_card=pan_card,
        aadhaar_card=aadhaar_card,
    )

    # Create the profile with image URL if provided
    created_profile = await create_agent_profile_for_user(
        current_user.id, profile_data, profile_image_url=profile_image_url
    )

    # Queue welcome email in background
    background_tasks.add_task(
        send_welcome_email_task, current_user.email, current_user.name
    )
    return created_profile


@router.get(
    "/",
    response_model=schema.AgentProfileResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Get Agent Profile",
    description="Get the agent profile for the authenticated user",
)
async def get_agent_profile(
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Get agent profile for the authenticated user."""
    logger.info(f"Getting agent profile for user {current_user.id}")
    profile = await get_agent_profile_by_user(current_user.id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent profile not found",
        )
    return profile


@router.put(
    "/",
    status_code=status.HTTP_200_OK,
    summary="Update Agent Profile",
    description="Update the agent profile for the authenticated user. Only provide fields you want to update - leave others empty to keep current values.",
)
async def update_agent_profile(
    profile_data: schema.AgentProfileUpdateSchema,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """
    Update agent profile for the authenticated user.

    Note: This is a partial update endpoint. Only provide the fields you want to change.
    Fields not provided will keep their current values. Empty fields will not change the database.
    """
    try:
        logger.info(f"Updating agent profile for user {current_user.id}")
        profile = await update_agent_profile_for_user(current_user.id, profile_data)
        if profile is None:
            # No changes were made
            return {"message": "At least one field must be provided for update"}
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found",
            )
        return profile
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete(
    "/",
    status_code=status.HTTP_200_OK,
    summary="Delete Agent Profile",
    description="Delete the agent profile for the authenticated user",
)
async def delete_agent_profile(
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Delete agent profile for the authenticated user."""
    logger.info(f"Deleting agent profile for user {current_user.id}")
    result = await delete_agent_profile_for_user(current_user.id)
    return result


@router.put(
    "/{user_id}/status",
    response_model=schema.AgentProfileResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Update Agent Status",
    description="Update the status of an agent profile (Admin only)",
)
async def update_agent_status(
    user_id: UUID,
    status_data: schema.AgentStatusUpdateSchema,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_auth_provider().get_current_user),
):
    """Update agent status (Admin only)."""
    logger.info(f"Updating agent status for user {user_id} to {status_data.status}")
    profile = await update_agent_status_for_user(user_id, status_data, current_user)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent profile not found",
        )

    background_tasks.add_task(
        send_agent_status_email_task,
        user_id,
        status_data.status,
        status_data.reason,
    )

    return profile


@router.get(
    "/all",
    response_model=List[schema.AgentProfileResponseSchema],
    status_code=status.HTTP_200_OK,
    summary="Get All Agent Profiles",
    description="Get all agent profiles (Admin only)",
)
async def get_all_agent_profiles(
    current_user=Depends(get_auth_provider().get_current_user),
    agent_status: Optional[AgentStatus] = Query(
        None, description="Filter by agent status"
    ),
):
    """Get all agent profiles (Admin only)."""
    logger.info(f"Getting all agent profiles for admin {current_user.id}")
    profiles = await get_all_agent_profiles_for_admin(
        current_user, agent_status=agent_status
    )
    return profiles
