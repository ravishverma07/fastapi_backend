import datetime
from uuid import uuid4

from sqlalchemy import Column, DateTime, MetaData
from sqlalchemy.dialects.postgresql import UUID

metadata_obj = MetaData()


def default_required_fields():
    return [
        Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            default=uuid4,
            unique=True,
            index=True,
        ),
        Column("created", DateTime, nullable=True, default=datetime.datetime.now),
        Column("updated", DateTime, nullable=True, default=datetime.datetime.now),
    ]
