from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SettingsIn(BaseModel):
    public_creator_profile: bool = True
    email_notifications: bool = True
    automatic_payouts: bool = False


class PayoutIn(BaseModel):
    amount: float = Field(ge=1000)
    bank_name: str = Field(min_length=2, max_length=100)
    account_number: str = Field(pattern=r"^\d{10}$")
    account_name: str = Field(min_length=2, max_length=120)


class PayoutOut(BaseModel):
    id: str
    amount: float
    bank_name: str
    account_number: str
    account_name: str
    status: str
    created_at: str


class CheckInIn(BaseModel):
    booking_code: str = Field(min_length=3, max_length=120)


class CheckInOut(BaseModel):
    success: bool
    message: str
    booking_reference: Optional[str] = None
    event_title: Optional[str] = None
    quantity: Optional[int] = None
    checked_in_at: Optional[str] = None


class ArtistIn(BaseModel):
    stage_name: str = Field(min_length=2, max_length=100)
    genre: str = Field(min_length=2, max_length=100)
    city: str = Field(default="Port Harcourt", max_length=100)
    bio: str = Field(default="", max_length=1000)
    instagram: str = Field(default="", max_length=255)
    website: str = Field(default="", max_length=255)


class StreamIn(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    stream_link: str = Field(pattern=r"^https?://")
    start_time: Optional[datetime] = None


class StreamOut(BaseModel):
    id: str
    title: str
    stream_link: str
    start_time: Optional[datetime] = None
    status: str


class SponsorIn(BaseModel):
    placement: str
    artwork_name: str = ""
    event_title: str = ""


class SponsorOut(BaseModel):
    id: str
    placement: str
    amount: float
    artwork_name: str
    event_title: str
    status: str


class AffiliateIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class AffiliateOut(BaseModel):
    id: str
    name: str
    ref_code: str
    visits: int