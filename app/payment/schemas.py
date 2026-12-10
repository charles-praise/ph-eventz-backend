from typing import Optional

from pydantic import BaseModel, Field


class WalletOut(BaseModel):
    balance: float


class WalletTxOut(BaseModel):
    id: str
    transaction_type: str
    title: str
    subtitle: str
    amount: float
    created_at: str


class PaymentMethodIn(BaseModel):
    label: str = Field(min_length=2, max_length=80)
    brand: str
    last_four: str = Field(pattern=r"^\d{4}$")
    is_default: bool = False


class PaymentMethodOut(BaseModel):
    id: str
    label: str
    brand: str
    last_four: str
    is_default: bool