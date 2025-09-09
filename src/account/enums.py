import enum


class UserRole(enum.Enum):
    RENTER = "renter"  # A user looking to rent a property.
    OWNER = "owner"  # A user who owns a property and wants to list it for rent.
    FIELD_AGENT = "field_agent"  # A user who collects property data.
    SUPPORT_AGENT = "support_agent"  # A user who handles support queries.
    ADMIN = "admin"  # A user with administrative control over the application.
    BROKER = "broker"  # A user who is a broker.


class AgentStatus(enum.Enum):
    PENDING = "PENDING"  # Agent profile submitted, waiting for approval
    APPROVED = "APPROVED"  # Agent profile approved and active
    REJECTED = "REJECTED"  # Agent profile rejected
    SUSPENDED = "SUSPENDED"  # Agent profile temporarily suspended
