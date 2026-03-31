import enum
from sqlalchemy import Integer, String, Boolean, Enum
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class UserRoleEnum(str, enum.Enum):
    ADMIN = "admin"
    USER  = "user"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id:            Mapped[int]  = mapped_column(Integer, primary_key=True, autoincrement=True)
    username:      Mapped[str]  = mapped_column(String(50), unique=True, nullable=False)
    full_name:     Mapped[str | None] = mapped_column(String(100), nullable=True)
    email:         Mapped[str]  = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str]  = mapped_column(String(255), nullable=False)
    role:          Mapped[UserRoleEnum] = mapped_column(Enum(UserRoleEnum), default=UserRoleEnum.USER, nullable=False)
    is_active:     Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
