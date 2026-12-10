from pydantic import BaseModel, EmailStr

from app.profile.enums import AccountStatus, UserRole


class UserOut(BaseModel):
    id: str
    email: EmailStr
    display_name: str
    role: UserRole
    account_status: AccountStatus
    phone: str = ""
    bio: str = ""

    @classmethod
    def from_profile(cls, p) -> "UserOut":
        return cls(
            id=str(p.id), email=p.email, display_name=p.display_name,
            role=p.role, account_status=p.account_status,
            phone=p.phone, bio=p.bio,
        )