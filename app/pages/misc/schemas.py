from pydantic import BaseModel, Field


class NotifOut(BaseModel):
    id: str
    title: str
    body: str
    notification_type: str
    is_read: bool
    created_at: str


class SafetyIn(BaseModel):
    report_type: str
    target: str = Field(min_length=2, max_length=240)
    reason: str
    details: str = Field(min_length=1, max_length=1000)


class SafetyOut(BaseModel):
    id: str
    report_type: str
    target: str
    reason: str
    details: str
    status: str
    created_at: str


class StatsOut(BaseModel):
    total_planners: int
    total_centers: int
    total_events: int
    published_events: int
    pending_events: int
    total_tickets_sold: int
    total_revenue: float
    total_commission: float


class StatusIn(BaseModel):
    status: str


class RoleIn(BaseModel):
    role: str


class CommissionIn(BaseModel):
    percentage: float