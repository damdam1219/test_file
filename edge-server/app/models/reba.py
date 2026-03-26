from sqlalchemy import Integer, Float, Boolean, DateTime, ForeignKey, Index, Enum, func, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, RiskLevelEnum


class RebaResult(Base):
    """
    REBA 자세 위험도 평가 결과.
    저장 조건: REBA 4점 이상만 저장.
    TTL: 30일 — alerts와 동일. uploaded=TRUE AND timestamp < NOW() - INTERVAL '30 days' 조건으로 삭제.
    """
    __tablename__ = "reba_results"

    id:              Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    camera_id:       Mapped[int]   = mapped_column(Integer, ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    track_id:        Mapped[int]   = mapped_column(Integer, nullable=False)
    timestamp:       Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)

    reba_score:      Mapped[int]   = mapped_column(Integer, nullable=False)
    risk_level:      Mapped[RiskLevelEnum] = mapped_column(Enum(RiskLevelEnum), nullable=False)

    # ─── Group A: 목·몸통·다리 ───────────────────────────────
    neck_score:      Mapped[int]   = mapped_column(Integer, nullable=False)
    trunk_score:     Mapped[int]   = mapped_column(Integer, nullable=False)
    legs_score:      Mapped[int]   = mapped_column(Integer, nullable=False)
    score_a:         Mapped[int]   = mapped_column(Integer, nullable=False)

    # ─── Group B: 상완·전완·손목 ─────────────────────────────
    upper_arm_score: Mapped[int]   = mapped_column(Integer, nullable=False)
    lower_arm_score: Mapped[int]   = mapped_column(Integer, nullable=False)
    wrist_score:     Mapped[int]   = mapped_column(Integer, nullable=False)
    score_b:         Mapped[int]   = mapped_column(Integer, nullable=False)

    joint_angles:    Mapped[dict]  = mapped_column(JSONB, nullable=False)  # 관절 각도 원본
    uploaded:        Mapped[bool]  = mapped_column(Boolean, default=False, nullable=False)  # 클라우드 전송 여부
    # TTL: alerts와 동일하게 30일 — uploaded=TRUE AND timestamp < NOW() - INTERVAL '30 days' 조건으로 삭제

    # ─── 관계 ────────────────────────────────────────────────
    camera     = relationship("Camera", back_populates="reba_results")
    reba_alert = relationship("RebaAlert", back_populates="reba_result", uselist=False)

    # ─── 제약 및 인덱스 ──────────────────────────────────────
    __table_args__ = (
        CheckConstraint("reba_score BETWEEN 1 AND 15", name="chk_reba_score_range"),
        Index("idx_reba_results_camera_id", "camera_id"),
        Index("idx_reba_results_track_id",  "track_id"),
        Index("idx_reba_results_timestamp", "timestamp"),
    )
