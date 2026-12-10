from enum import Enum


class PayoutStatus(str, Enum):
    PENDING = "Pending"
    PROCESSING = "Processing"
    PAID = "Paid"
    REJECTED = "Rejected"


class SponsorshipStatus(str, Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    DECLINED = "Declined"


class LivestreamStatus(str, Enum):
    SCHEDULED = "Scheduled"
    CANCELLED = "Cancelled"