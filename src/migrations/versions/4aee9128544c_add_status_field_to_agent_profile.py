"""
add_status_field_to_agent_profile.

Revision ID: 4aee9128544c
Revises: d4140b59645f
Create Date: 2025-08-14 16:13:03.382020
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "4aee9128544c"
down_revision = "d4140b59645f"
branch_labels = None
depends_on = None


def upgrade():
    # Add status column to agent_profile table
    op.add_column(
        "agent_profile",
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
    )


def downgrade():
    # Remove status column from agent_profile table
    op.drop_column("agent_profile", "status")
