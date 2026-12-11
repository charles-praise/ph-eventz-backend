from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.events.venues.enums import CenterStatus
from core.db import Base


class EventCenter(Base):
    __tablename__ = "event_centers"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(
        Text, default="", server_default="", nullable=False
    )
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    area: Mapped[str] = mapped_column(
        String(120), default="", server_default="", nullable=False
    )
    capacity: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    facilities: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}", nullable=False
    )
    photo_urls: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}", nullable=False
    )
    contact_phone: Mapped[str] = mapped_column(
        String(32), default="", server_default="", nullable=False
    )
    contact_email: Mapped[str] = mapped_column(
        String(255), default="", server_default="", nullable=False
    )
    status: Mapped[CenterStatus] = mapped_column(
        SAEnum(CenterStatus, native_enum=False, length=20),
        default=CenterStatus.PENDING,
        server_default=CenterStatus.PENDING.value,
        nullable=False, index=True,
    )
    save_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now(), nullable=False,
    )