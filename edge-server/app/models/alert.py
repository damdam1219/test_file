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
    timestamp:     Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    uploaded:      Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    snapshot_path: Mapped[str | None] = mapped_column(String(500), nullable=True)  # 바운딩박스 포함 스냅샷 경로

    # ─── 관계 ────────────────────────────────────────────────
    camera           = relationship("Camera", back_populates="alerts")
    fatigue_alert    = relationship("FatigueAlert",    back_populates="alert", uselist=False, cascade="all, delete-orphan")
    repetition_alert = relationship("RepetitionAlert", back_populates="alert", uselist=False, cascade="all, delete-orphan")
    danger_alert     = relationship("DangerAlert",     back_populates="alert", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_alerts_camera_id",  "camera_id"),
        Index("idx_alerts_timestamp",  "timestamp"),
        Index("idx_alerts_alert_type", "alert_type"),
    )


class FatigueAlert(Base):
    """
    피로도 알림 세부 — 알림 발생 시점 스냅샷.
    TTL: alerts 테이블 CASCADE 삭제 (30일)
    """
    __tablename__ = "fatigue_alerts"

    id:                Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id:          Mapped[int]   = mapped_column(Integer, ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False)
    fatigue_pct:       Mapped[float] = mapped_column(Float, nullable=False)   # 알림 발생 시점 피로도 %
    accumulated_min:   Mapped[float] = mapped_column(Float, nullable=False)   # 위험자세 누적시간(분)
    avg_reba:          Mapped[float] = mapped_column(Float, nullable=False)   # 당시 REBA 평균
    peak_reba:         Mapped[int]   = mapped_column(Integer, nullable=False) # 당시 REBA 최고값
    primary_body_part: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 주 위험 부위

    alert = relationship("Alert", back_populates="fatigue_alert")


class RepetitionAlert(Base):
    """
    반복동작 알림 세부 — 알림 발생 시점 스냅샷.
    TTL: alerts 테이블 CASCADE 삭제 (30일)
    """
    __tablename__ = "repetition_alerts"

    id:               Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id:         Mapped[int]   = mapped_column(Integer, ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False)
    repetition_count: Mapped[int]   = mapped_column(Integer, nullable=False)          # 반복 횟수
    pattern_duration: Mapped[float] = mapped_column(Float, nullable=False)            # 패턴 지속시간(초)
    rep_per_min:      Mapped[float] = mapped_column(Float, nullable=False)            # 분당 반복 횟수
    dtw_similarity:   Mapped[float] = mapped_column(Float, nullable=False)            # DTW 유사도
    body_part:        Mapped[str | None] = mapped_column(String(50), nullable=True)   # 반복 신체부위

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
