from pydantic import BaseModel, ConfigDict, EmailStr, constr


class AuthBase(BaseModel):
    email: EmailStr


class RegisterRequest(AuthBase):
    password: constr(min_length=8, max_length=100)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "password": "Strongp@ssword123",
            }
        }
    )


class LoginRequest(AuthBase):
    password: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "password": "Strongp@ssword123",
            }
        }
    )
