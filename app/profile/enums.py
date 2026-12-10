from enum import Enum


class UserRole(str, Enum):
    VISITOR = "visitor"
    PLANNER = "planner"
    EVENT_CENTER = "event_center"
    ADMIN = "admin"


class AccountStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REJECTED = "rejected"