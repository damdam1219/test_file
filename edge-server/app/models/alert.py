from sqlalchemy import Integer, Float, String, Boolean, DateTime, ForeignKey, Index, Enum, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, AlertTypeEnum, AlertLevelEnum, DangerTypeEnum


class Alert(Base):
    """
    경고 공통 부모 테이블.
    TTL: 30일 — uploaded=TRUE AND timestamp < NOW() - INTERVAL '30 days' 조건으로 삭제.
    """
    __tablename__ = "alerts"

    id:          Mapped[int]  = mapped_column(Integer, primary_key=True, autoincrement=True)
    camera_id:   Mapped[int]  = mapped_column(Integer, ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    track_id:    Mapped[int]  = mapped_column(Integer, nullable=False)
    alert_type:  Mapped[AlertTypeEnum]  = mapped_column(Enum(AlertTypeEnum), nullable=False)
    alert_level: Mapped[AlertLevelEnum] = mapped_column(Enum(AlertLevelEnum), nullable=False)
    message:     Mapped[str]  = mapped_column(String(255), nullable=False)
    timestamp:   Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    uploaded:    Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ─── 관계 ────────────────────────────────────────────────
    camera           = relationship("Camera", back_populates="alerts")
    reba_alert       = relationship("RebaAlert",       back_populates="alert", uselist=False, cascade="all, delete-orphan")
    fatigue_alert    = relationship("FatigueAlert",    back_populates="alert", uselist=False, cascade="all, delete-orphan")
    repetition_alert = relationship("RepetitionAlert", back_populates="alert", uselist=False, cascade="all, delete-orphan")
    danger_alert     = relationship("DangerAlert",     back_populates="alert", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_alerts_camera_id",  "camera_id"),
        Index("idx_alerts_timestamp",  "timestamp"),
        Index("idx_alerts_alert_type", "alert_type"),
    )


class RebaAlert(Base):
    """REBA 위험자세 경고 세부"""
    __tablename__ = "reba_alerts"

    id:               Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id:         Mapped[int]   = mapped_column(Integer, ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False)
    reba_result_id:   Mapped[int]   = mapped_column(Integer, ForeignKey("reba_results.id"), nullable=False)
    posture_class:    Mapped[str | None] = mapped_column(String(50), nullable=True)
    stgcn_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    alert       = relationship("Alert",      back_populates="reba_alert")
    reba_result = relationship("RebaResult", back_populates="reba_alert")


class FatigueAlert(Base):
    """피로도 누적 경고 세부"""
    __tablename__ = "fatigue_alerts"

    id:                Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id:          Mapped[int]   = mapped_column(Integer, ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False)
    fatigue_score:     Mapped[float] = mapped_column(Float, nullable=False)
    fatigue_pct:       Mapped[float] = mapped_column(Float, nullable=False)
    accumulated_min:   Mapped[float] = mapped_column(Float, nullable=False)
    avg_reba:          Mapped[float] = mapped_column(Float, nullable=False)
    peak_reba:         Mapped[int]   = mapped_column(Integer, nullable=False)
    primary_body_part: Mapped[str | None] = mapped_column(String(50), nullable=True)
    posture_class:     Mapped[str | None] = mapped_column(String(50), nullable=True)

    alert = relationship("Alert", back_populates="fatigue_alert")


class RepetitionAlert(Base):
    """반복행동 경고 세부"""
    __tablename__ = "repetition_alerts"

    id:               Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id:         Mapped[int]   = mapped_column(Integer, ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False)
    repetition_count: Mapped[int]   = mapped_column(Integer, nullable=False)
    pattern_duration: Mapped[float] = mapped_column(Float, nullable=False)   # 패턴 지속 시간(초)
    rep_per_min:      Mapped[float] = mapped_column(Float, nullable=False)   # 분당 반복 횟수
    dtw_similarity:   Mapped[float] = mapped_column(Float, nullable=False)
    body_part:        Mapped[str | None] = mapped_column(String(50), nullable=True)
    action_class:     Mapped[str | None] = mapped_column(String(50), nullable=True)
    sequence_id:      Mapped[str | None] = mapped_column(String(36), nullable=True)  # action_sequences 참조

    alert = relationship("Alert", back_populates="repetition_alert")


class DangerAlert(Base):
    """
    위험행동 경고 세부.
    snapshot_path: 비식별화 이미지 로컬 파일 경로. TTL 30일 (alerts TTL과 동일).
    """
    __tablename__ = "danger_alerts"

    id:               Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id:         Mapped[int]   = mapped_column(Integer, ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False)
    danger_type:      Mapped[DangerTypeEnum] = mapped_column(Enum(DangerTypeEnum), nullable=False)
    confidence:       Mapped[float] = mapped_column(Float, nullable=False)
    bbox:             Mapped[dict]  = mapped_column(JSONB, nullable=False)           # {x, y, w, h}
    involved_objects: Mapped[dict | None] = mapped_column(JSONB, nullable=True)     # 관련 객체 목록
    snapshot_path:    Mapped[str | None]  = mapped_column(String(500), nullable=True)  # 로컬 파일 경로

    alert = relationship("Alert", back_populates="danger_alert")
