from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    userid:   str
    username: str | None = None
    email:    EmailStr
    password: str


class LoginRequest(BaseModel):
    userid:   str
    password: str


class UserResponse(BaseModel):
    id:       int
    userid:   str
    username: str | None
    email:    str
    role:     str

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    expires_in:   int           # Access Token 만료까지 남은 초
    user:         UserResponse
