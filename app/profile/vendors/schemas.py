from pydantic import BaseModel, EmailStr, Field


class VendorOut(BaseModel):
    id: str
    business_name: str
    category: str
    description: str
    contact_email: str
    phone: str
    photo_url: str
    service_areas: list[str]
    verified: bool


class ApplicationIn(BaseModel):
    business_name: str = Field(min_length=2, max_length=140)
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=500)
    contact_email: EmailStr


class EnquiryIn(BaseModel):
    event_organiser_name: str = Field(min_length=2, max_length=120)
    event_organiser_email: EmailStr
    event_organiser_phone: str = ""
    event_date: str = ""
    event_description: str = ""