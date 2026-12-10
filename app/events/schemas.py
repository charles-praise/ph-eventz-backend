from datetime import date
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.events.enums import EventStatus


class EventIn(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    venue: str = Field(min_length=2, max_length=180)
    event_date: date
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    ticket_price: float = 0
    capacity: int = Field(ge=1, le=1_000_000)
    category: str = "Other"
    organiser_name: str = ""
    contact_email: str = ""
    description: str = ""
    banner_image_url: str = ""


class EventOut(BaseModel):
    id: str
    title: str
    venue: str
    event_date: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    ticket_price: float
    capacity: int
    category: str
    organiser_name: str
    contact_email: str
    description: str
    banner_image_url: str
    performer_name: str
    location_area: str
    save_count: int
    status: EventStatus


class TicketTypeIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    price: float = Field(ge=0)
    quantity_available: int = Field(ge=0)


class TicketTypeOut(BaseModel):
    id: str
    name: str
    price: float
    quantity_available: int
    quantity_sold: int


class PurchaseIn(BaseModel):
    event_id: str
    ticket_type_id: Optional[str] = None
    quantity: int = 1
    buyer_email: EmailStr


class PurchaseOut(BaseModel):
    booking_reference: str
    total_paid: float
    commission_amount: float
    payment_status: str


class FavouriteRow(BaseModel):
    event_id: str
    visitor_id: str


class ToggleOut(BaseModel):
    saved: bool
    count: int


class TicketRow(BaseModel):
    id: str
    booking_reference: str
    event_title: str
    event_date: str
    event_time: str
    venue: str
    quantity: int
    status: str