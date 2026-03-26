import enum
from datetime import datetime
from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    """created_at / updated_at 자동 관리"""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), server_default=func.now(),
        onupdate=func.now(), nullable=False
    )


# ─── ENUM 정의 ───────────────────────────────────────────────

class RiskLevelEnum(str, enum.Enum):
    LOW       = "LOW"
    MEDIUM    = "MEDIUM"
    HIGH      = "HIGH"
    VERY_HIGH = "VERY_HIGH"


class AlertTypeEnum(str, enum.Enum):
    REBA       = "reba"
    FATIGUE    = "fatigue"
    REPETITION = "repetition"
    DANGER     = "danger"


class AlertLevelEnum(str, enum.Enum):
    WARNING = "warning"
    DANGER  = "danger"


class DangerTypeEnum(str, enum.Enum):
    FALL       = "fall"
    COLLISION  = "collision"
    PPE        = "ppe"
    RESTRICTED = "restricted"


class SaveReasonEnum(str, enum.Enum):
    REBA_HIGH    = "reba_high"
    FATIGUE_HIGH = "fatigue_high"
    REPETITION   = "repetition"
    ALERT_TRIGGER = "alert_trigger"
    MANUAL       = "manual"


class UploadStatusEnum(str, enum.Enum):
    PENDING    = "pending"
    UPLOADING  = "uploading"
    DONE       = "done"
    FAILED     = "failed"
