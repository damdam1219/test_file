from sqlalchemy import Integer, Float, String, Boolean, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class FatigueLog(Base):
    """
    피로도 누적 시계열 (30초 단위 기록).
    TTL: 7일 — synced=TRUE AND logged_at < NOW() - INTERVAL '7 days' 조건으로 삭제.
    """
    __tablename__ = "fatigue_logs"

    id:                Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    camera_id:         Mapped[int]   = mapped_column(Integer, ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    track_id:          Mapped[int]   = mapped_column(Integer, nullable=False)

    fatigue_score:     Mapped[float] = mapped_column(Float, nullable=False)        # 피로도 점수 (60 이상 트리거)
    fatigue_pct:       Mapped[float] = mapped_column(Float, nullable=False)        # 피로도 % (0~100)
    accumulated_min:   Mapped[float] = mapped_column(Float, nullable=False)        # 위험자세 누적 시간(분)
    avg_reba:          Mapped[float] = mapped_column(Float, nullable=False)        # 구간 REBA 평균
    peak_reba:         Mapped[int]   = mapped_column(Integer, nullable=False)      # 구간 REBA 최고값
    posture_class:     Mapped[str | None] = mapped_column(String(50), nullable=True)   # ST-GCN 분류 클래스
    primary_body_part: Mapped[str | None] = mapped_column(String(50), nullable=True)   # 주 위험 신체 부위

    logged_at:         Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    synced:            Mapped[bool]  = mapped_column(Boolean, default=False, nullable=False)

    # ─── 관계 ────────────────────────────────────────────────
    camera = relationship("Camera", back_populates="fatigue_logs")

    # ─── 인덱스 ──────────────────────────────────────────────
    __table_args__ = (
        Index("idx_fatigue_logs_camera_id", "camera_id"),
        Index("idx_fatigue_logs_track_id",  "track_id"),
        Index("idx_fatigue_logs_logged_at", "logged_at"),
    )
