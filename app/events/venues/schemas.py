from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class CenterIn(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str = ""
    address: str = Field(min_length=2, max_length=255)
    area: str = ""
    capacity: int = 0
    facilities: list[str] = []
    contact_phone: str = ""
    contact_email: str = ""


class CenterOut(BaseModel):
    id: str
    name: str
    description: str
    address: str
    area: str
    capacity: int
    facilities: list[str]
    contact_phone: str
    contact_email: str
    status: str
    save_count: int