from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    username:  str
    full_name: str | None = None
    email:     EmailStr
    password:  str


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id:        int
    username:  str
    full_name: str | None
    email:     str
    role:      str

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user:         UserResponse
