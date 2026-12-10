from enum import Enum


class EventStatus(str, Enum):
    DRAFT = "Draft"
    PENDING = "Pending"
    APPROVED = "Approved"
    PUBLISHED = "Published"
    REJECTED = "Rejected"
    REMOVED = "Removed"
    PAST = "Past"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    SUCCESSFUL = "successful"
    FAILED = "failed"
    REFUNDED = "refunded"


class TicketRowStatus(str, Enum):
    UPCOMING = "Upcoming"
    PAST = "Past"