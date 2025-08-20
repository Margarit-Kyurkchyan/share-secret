from pydantic import BaseModel, ConfigDict, EmailStr

from app.core.enums import UserRole


class UserBase(BaseModel):
    email: EmailStr
    is_active: bool = True


class UserCreate(UserBase):
    id: str
    password: str


class UserOut(BaseModel):
    id: str
    email: EmailStr
    is_active: bool
    role: UserRole
    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    is_active: bool | None = None


class RoleUpdate(BaseModel):
    role: UserRole


class CountOut(BaseModel):
    count: int


class DeleteOut(BaseModel):
    ok: bool
    deleted: int
