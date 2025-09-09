import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status

from account.crud import (
    check_agent_profile_exists,
    create_agent_profile,
    delete_account_by_user_id,
    delete_agent_profile,
    delete_auh0_mapping_by_user_id,
    delete_user_by_user_id,
    get_agent_profile_by_user_id,
    get_all_agent_profiles,
    get_auh0_mapping_by_user_id,
    get_user_by_email,
    get_user_by_id,
    get_users,
    is_user_exists,
    save_register_account_user,
    save_register_auth0mapping_user,
    save_register_user,
    update_agent_profile,
    update_agent_status,
    update_user_on_account_user,
    update_user_role,
)
from account.enums import AgentStatus
from account.models import UserRole
from account.schema import (
    AgentProfileCreateSchema,
    AgentProfileResponseSchema,
    AgentProfileUpdateSchema,
    AgentStatusUpdateSchema,
    AllUserSchema,
    CustomUserSchema,
    UpdateUserRoleSchema,
    UserResponseSchema,
)
from account.user_data import return_user_data
from auth_module.auth0_management import (
    ManagementApiException,
    create_new_user_on_auth0,
    delete_user_from_auth0,
)
from auth_module.authorization import get_auth_provider
from auth_module.dependencies import Auth0JWT
from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper
from easy_rent.config import APPLICATION_SETTINGS
from easy_rent.dependencies import database_connect
from easy_rent.status_messages import response_status

logger = logging.getLogger(__name__)


@database_connect
async def create_user(
    token: Auth0JWT, role: UserRole, db: ConnectionCompatibilityWrapper
) -> UserResponseSchema:
    try:
        assert token.email is not None, "Email is missing"
        user_exists = await is_user_exists(db=db, email=token.email, auth_id=token.sub)
        if user_exists is True:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=response_status.USER_EXISTS,
            )
        user_dict = {"name": token.name, "email": token.email, "phone": token.phone}
        logger.info(f"User details {user_dict}")
        user_obj = await save_register_user(user_input_schema=user_dict, db=db)
        if user_obj is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=user_obj
            )
        user_id: str = str(user_obj.id)
        payload = {
            "user_id": user_id,
            "user_role": role,
        }
        account_obj = await save_register_account_user(user_input_schema=payload, db=db)
        if account_obj is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=account_obj
            )
        update_payload = {"account_id": str(account_obj)}
        await update_user_on_account_user(
            id=account_obj, update_user_schema=update_payload, db=db
        )
        auth_mapping_payload = {"auth0_id": token.sub, "user_id": user_id}
        auth0_mapping = await save_register_auth0mapping_user(
            user_input_schema=auth_mapping_payload, db=db
        )
        if auth0_mapping is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Auth mapping not found"
            )
        return await return_user_data(user_id=user_id, db=db)
    except HTTPException:
        raise


@database_connect
async def create_staff_user(
    staff_user: CustomUserSchema,
    current_user: UserResponseSchema,
    db: ConnectionCompatibilityWrapper,
) -> UserResponseSchema:
    try:
        user_dict: Dict[str, str] = staff_user.dict()
        user_dict.pop("password")
        user_dict.pop("email_verified")
        user_dict.pop("connection")
        user_dict.pop("verify_email")
        user = await get_user_by_email(db=db, email=user_dict.get("email"))
        if user is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=response_status.USER_EXISTS,
            )
        auh0_user = await create_new_user_on_auth0(staff_user)
        if "user_id" not in auh0_user.keys():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Fail to create user on auth0",
            )
        user_dict.update(
            {
                "name": staff_user.name.lower(),
                "email": staff_user.email.lower(),
                "owner_account_id": current_user.account_id,  # type: ignore
            }
        )
        user_obj = await save_register_user(user_input_schema=user_dict, db=db)
        if user_obj is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=user_obj
            )
        user_id: str = str(user_obj.id)
        payload = {
            "user_id": user_id,
            "user_role": UserRole.SUPPORT_AGENT,
        }
        account_obj = await save_register_account_user(user_input_schema=payload, db=db)
        if account_obj is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=account_obj
            )
        update_payload = {"account_id": account_obj}
        await update_user_on_account_user(
            id=account_obj, update_user_schema=update_payload, db=db
        )
        auth_mapping_payload = {
            "auth0_id": auh0_user["user_id"],
            "user_id": user_id,
        }
        auth0_mapping = await save_register_auth0mapping_user(
            user_input_schema=auth_mapping_payload, db=db
        )
        if auth0_mapping is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Auth mapping not found"
            )
        return await return_user_data(user_id=user_id, db=db)
    except HTTPException:
        raise


async def current_user(current_user=Depends(get_auth_provider().get_current_user)):
    return current_user


@database_connect
async def get_user_by_user_id(user_id: UUID, db: ConnectionCompatibilityWrapper):
    return await get_user_by_id(db=db, user_id=user_id)


@database_connect
async def get_all_users(
    current_user: UserResponseSchema, db: ConnectionCompatibilityWrapper
) -> AllUserSchema:
    # try:
    users = await get_users(db, current_user)
    if users is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=response_status.DATA_NOT_FOUND
        )
    return AllUserSchema.parse_obj(users)


@database_connect
async def delete_user(
    user_id: UUID, current_user, db: ConnectionCompatibilityWrapper
) -> None:
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=response_status.ACTION_DENIED,
        )
    user_instance = await get_user_by_id(db=db, user_id=user_id)
    if user_instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=response_status.INVALID_USER_ID,
        )
    if user_instance.owner_account_id != current_user.account_id and current_user.is_site_admin is False:  # type: ignore
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=response_status.ACTION_DENIED,
        )
    auth0_mapping = await get_auh0_mapping_by_user_id(db=db, user_id=user_id)
    if auth0_mapping is None:
        logger.error(
            f"No auth0 accounts attached to user {user_id}", extra={"user_id": user_id}
        )
        return None
    try:
        await delete_user_from_auth0(auth0_mapping.auth0_id, db)
    except ManagementApiException as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(err),
        )
    try:
        await delete_auh0_mapping_by_user_id(auth0_mapping.user_id, db)
    except ManagementApiException as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(err),
        )
    try:
        await delete_account_by_user_id(auth0_mapping.user_id, db)
    except ManagementApiException as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(err),
        )
    try:
        await delete_user_by_user_id(auth0_mapping.user_id, db)
    except ManagementApiException as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(err),
        )


# Agent Profile Utility Functions
@database_connect
async def create_agent_profile_for_user(
    user_id: UUID,
    profile_data: AgentProfileCreateSchema,
    db: ConnectionCompatibilityWrapper,
    profile_image_url: Optional[str] = None,
) -> AgentProfileResponseSchema:
    """Create agent profile for a user."""
    try:
        # Check if profile already exists
        profile_exists = await check_agent_profile_exists(user_id, db)
        if profile_exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Agent profile already exists for this user",
            )

        # Create the profile
        profile = await create_agent_profile(
            user_id, profile_data, db, profile_image_url
        )
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create agent profile",
            )

        logger.info(f"Created agent profile for user {user_id}")

        return profile

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating agent profile for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error while creating agent profile",
        )


@database_connect
async def get_agent_profile_by_user(
    user_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> AgentProfileResponseSchema:
    """Get agent profile for a user."""
    try:
        profile = await get_agent_profile_by_user_id(user_id, db)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found for this user",
            )

        return profile

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting agent profile for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error while retrieving agent profile",
        )


@database_connect
async def update_agent_profile_for_user(
    user_id: UUID,
    profile_data: AgentProfileUpdateSchema,
    db: ConnectionCompatibilityWrapper,
) -> Optional[AgentProfileResponseSchema]:
    """Update agent profile for a user."""
    try:
        # Check if profile exists
        profile_exists = await check_agent_profile_exists(user_id, db)
        if not profile_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found for this user",
            )

        # Update the profile
        profile = await update_agent_profile(user_id, profile_data, db)
        if profile is None:
            return None

        logger.info(f"Updated agent profile for user {user_id}")
        return profile

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating agent profile for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error while updating agent profile",
        )


@database_connect
async def delete_agent_profile_for_user(
    user_id: UUID,
    db: ConnectionCompatibilityWrapper,
) -> Dict[str, str]:
    """Delete agent profile for a user."""
    try:
        # Check if profile exists
        profile_exists = await check_agent_profile_exists(user_id, db)
        if not profile_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found for this user",
            )

        # Delete the profile
        success = await delete_agent_profile(user_id, db)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to delete agent profile",
            )

        logger.info(f"Deleted agent profile for user {user_id}")
        return {"message": "Agent profile deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting agent profile for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error while deleting agent profile",
        )


@database_connect
async def update_agent_status_for_user(
    user_id: UUID,
    status_data: AgentStatusUpdateSchema,
    current_user: UserResponseSchema,
    db: ConnectionCompatibilityWrapper,
) -> AgentProfileResponseSchema:
    """Update agent profile status (admin only)"""
    try:
        # Check if current user has permission (site admin or admin role)
        if not current_user.is_site_admin and current_user.user_role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can update agent status",
            )

        # Check if profile exists
        profile_exists = await check_agent_profile_exists(user_id, db)
        if not profile_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found for this user",
            )

        # Validate reason for rejection/suspension
        if (
            status_data.status in [AgentStatus.REJECTED, AgentStatus.SUSPENDED]
            and not status_data.reason
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reason is required for rejection or suspension",
            )

        # Update the status
        profile = await update_agent_status(user_id, status_data, db)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update agent status",
            )

        logger.info(
            f"Updated agent status to {status_data.status.value} for user {user_id}"
        )

        # Email will be sent via BackgroundTasks in router

        return profile

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating agent status for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error while updating agent status",
        )


@database_connect
async def get_all_agent_profiles_for_admin(
    current_user: UserResponseSchema,
    db: ConnectionCompatibilityWrapper,
    agent_status: Optional[AgentStatus] = None,
) -> List[AgentProfileResponseSchema]:
    """Get all agent profiles (admin only)"""
    try:
        # Check if current user has permission (site admin or admin role)
        if not current_user.is_site_admin and current_user.user_role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can view all agent profiles",
            )

        # Get all profiles
        profiles = (
            await get_all_agent_profiles(db, agent_status)
            if agent_status
            else await get_all_agent_profiles(db)
        )

        logger.info(
            f"Retrieved {len(profiles)} agent profiles for admin {current_user.id}"
        )
        return profiles

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error retrieving agent profiles for admin {current_user.id}: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error while retrieving agent profiles",
        )


@database_connect
async def update_user_role_for_user(
    user_id: UUID,
    payload: UpdateUserRoleSchema,
    current_user: UserResponseSchema,
    db: ConnectionCompatibilityWrapper,
) -> Dict[str, str]:
    """Update a user's role (temporarily allowed for any authenticated user)."""
    # Note: No admin check per current requirement

    user_instance = await get_user_by_id(db=db, user_id=user_id)
    if user_instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=response_status.INVALID_USER_ID,
        )

    ok = await update_user_role(user_id, payload, db)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update user role",
        )

    return {"message": "User role updated successfully"}


# ---------------------- Email Utilities (SMTP) ----------------------
def _send_email_smtp(subject: str, html_body: str, to_email: str) -> bool:
    smtp_host = APPLICATION_SETTINGS.smtp_host
    smtp_port = APPLICATION_SETTINGS.smtp_port
    smtp_user = APPLICATION_SETTINGS.smtp_user
    smtp_password = APPLICATION_SETTINGS.smtp_password
    from_email = APPLICATION_SETTINGS.smtp_from_email
    from_name = APPLICATION_SETTINGS.smtp_from_name

    if not smtp_host or not smtp_user or not smtp_password:
        logger.error("SMTP configuration is incomplete. Skipping email send.")
        return False

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = f"{from_name} <{from_email}>"
    message["To"] = to_email
    message.attach(MIMEText(html_body, "html"))

    try:
        if APPLICATION_SETTINGS.smtp_use_ssl:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(smtp_host, smtp_port, context=context) as server:
                server.login(smtp_user, smtp_password)
                server.sendmail(from_email, [to_email], message.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port) as server:
                if APPLICATION_SETTINGS.smtp_use_tls:
                    server.starttls(context=ssl.create_default_context())
                server.login(smtp_user, smtp_password)
                server.sendmail(from_email, [to_email], message.as_string())
        logger.info(f"Email sent to {to_email} with subject '{subject}'")
        return True
    except Exception as exc:  # pragma: no cover
        logger.error(f"Failed to send email to {to_email}: {exc}")
        return False


def _build_welcome_email_html(name: Optional[str]) -> str:
    safe_name = name or "there"
    return f"""
    <html>
      <body style='font-family: Arial, sans-serif;'>
        <h2>Welcome to Kirayepe, {safe_name}!</h2>
        <p>Your agent profile has been created successfully and is currently under review.</p>
        <p>Our team will review your profile and get back to you within 24-48 hours.</p>
        <p>You'll receive an email once your profile is approved or if changes are needed.</p>
        <br/>
        <p>Best regards,<br/>Kirayepe Team</p>
      </body>
    </html>
    """.strip()


def _build_status_email_html(
    name: Optional[str], new_status: str, reason: Optional[str]
) -> str:
    safe_name = name or "there"
    extra = ""
    if reason:
        extra = f"<p><strong>Reason:</strong> {reason}</p>"
    return f"""
    <html>
      <body style='font-family: Arial, sans-serif;'>
        <h2>Hello {safe_name},</h2>
        <p>Your agent profile status has been updated to <strong>{new_status}</strong>.</p>
        {extra}
        <p>If you have questions, please contact support.</p>
        <br/>
        <p>Best regards,<br/>Kirayepe Team</p>
      </body>
    </html>
    """.strip()


def send_welcome_email_task(to_email: str, name: Optional[str]) -> None:
    subject = "Welcome to Kirayepe - Agent Profile Created"
    html = _build_welcome_email_html(name)
    _send_email_smtp(subject, html, to_email)


def send_agent_status_email_task(
    to_email: str, name: Optional[str], new_status: str, reason: Optional[str] = None
) -> None:
    subject = f"Agent Profile Status: {new_status}"
    html = _build_status_email_html(name, new_status, reason)
    _send_email_smtp(subject, html, to_email)
