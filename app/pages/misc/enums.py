from enum import Enum


class NotificationType(str, Enum):
    TICKET = "ticket"
    REMINDER = "reminder"
    DISCOVERY = "discovery"
    PROMOTION = "promotion"


class SafetyStatus(str, Enum):
    NEW = "New"
    REVIEWING = "Reviewing"
    RESOLVED = "Resolved"
    DISMISSED = "Dismissed"