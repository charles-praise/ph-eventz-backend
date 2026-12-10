from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.db import Base
from app.profile.enums import AccountStatus, UserRole

if TYPE_CHECKING:
    from creator.models import ArtistProfile, CreatorSettings


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    display_name: Mapped[str] = mapped_column(
        String(120), nullable=False, default="", server_default=""
    )
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, native_enum=False, length=20),
        nullable=False, default=UserRole.VISITOR,
        server_default=UserRole.VISITOR.value, index=True,
    )
    account_status: Mapped[AccountStatus] = mapped_column(
        SAEnum(AccountStatus, native_enum=False, length=20),
        nullable=False, default=AccountStatus.ACTIVE,
        server_default=AccountStatus.ACTIVE.value, index=True,
    )
    phone: Mapped[str] = mapped_column(
        String(32), nullable=False, default="", server_default=""
    )
    bio: Mapped[str] = mapped_column(
        String(1000), nullable=False, default="", server_default=""
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now(), nullable=False,
    )

    creator_settings: Mapped[Optional["CreatorSettings"]] = relationship(
        back_populates="user", cascade="all, delete-orphan",
        uselist=False, lazy="selectin",
    )
    artist_profile: Mapped[Optional["ArtistProfile"]] = relationship(
        back_populates="user", cascade="all, delete-orphan",
        uselist=False, lazy="selectin",
    )
    
    email_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    @property
    def is_active(self) -> bool:
        return self.account_status == AccountStatus.ACTIVE

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN and self.is_active

    @property
    def is_planner(self) -> bool:
        return self.role == UserRole.PLANNER and self.is_active

    @property
    def is_event_center(self) -> bool:
        return self.role == UserRole.EVENT_CENTER and self.is_active