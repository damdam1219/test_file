from sqlalchemy import Integer, String, Text, Boolean, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class Camera(Base, TimestampMixin):
    __tablename__ = "cameras"

    id:              Mapped[int]  = mapped_column(Integer, primary_key=True, autoincrement=True)
    cloud_camera_id: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)
    name:            Mapped[str]  = mapped_column(String(100), nullable=False)
    zone:            Mapped[str]  = mapped_column(String(100), nullable=False)
    description:     Mapped[str | None] = mapped_column(Text, nullable=True)
    rtsp_url:        Mapped[str]  = mapped_column(Text, nullable=False)
    enabled:         Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ─── 관계 ────────────────────────────────────────────────
    worker_tracks    = relationship("WorkerTrack",    back_populates="camera", cascade="all, delete-orphan")
    reba_results     = relationship("RebaResult",     back_populates="camera", cascade="all, delete-orphan")
    fatigue_logs     = relationship("FatigueLog",     back_populates="camera", cascade="all, delete-orphan")
    alerts           = relationship("Alert",          back_populates="camera", cascade="all, delete-orphan")
    action_sequences = relationship("ActionSequence", back_populates="camera", cascade="all, delete-orphan")
    daily_reports    = relationship("DailyReport",    back_populates="camera")
