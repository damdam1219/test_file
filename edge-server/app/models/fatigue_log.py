from sqlalchemy import Integer, Float, String, Boolean, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class FatigueLog(Base):
    """
    피로도 누적 시계열 (30초 단위 기록).

    TTL 정책 (엣지 로컬DB):
      - synced=TRUE 이고 logged_at < NOW() - INTERVAL '7 days' → 삭제
      - 클라우드로 전송된 데이터는 cloud_daily_reports에 영구 보관

    저장 주기: 30초마다 1회 (작업자 감지 시에만)
    하루 8시간 기준 작업자 1명당 약 960행
    """
    __tablename__ = "fatigue_logs"

    id:       Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    camera_id: Mapped[int] = mapped_column(Integer, ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    track_id:  Mapped[int] = mapped_column(Integer, nullable=False)

    # ─── 종합 피로도 ──────────────────────────────────────────
    fatigue_pct:      Mapped[float] = mapped_column(Float, nullable=False)   # 종합 피로도 % (0~100)
    accumulated_min:  Mapped[float] = mapped_column(Float, nullable=False)   # 위험자세 누적시간(분)
    avg_reba:         Mapped[float] = mapped_column(Float, nullable=False)   # 30초 구간 REBA 평균
    peak_reba:        Mapped[int]   = mapped_column(Integer, nullable=False) # 30초 구간 REBA 최고값

    # ─── 부위별 피로도 (레이더차트 · 패턴분석 · 랭킹용) ──────
    neck_fatigue:      Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 목
    trunk_fatigue:     Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 몸통
    legs_fatigue:      Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 다리
    upper_arm_fatigue: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 상완
    lower_arm_fatigue: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 전완
    wrist_fatigue:     Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 손목

    # ─── 메타 ────────────────────────────────────────────────
    primary_body_part: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 가장 피로도 높은 부위

    logged_at: Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    synced:    Mapped[bool]   = mapped_column(Boolean, default=False, nullable=False)  # 클라우드 전송 여부

    # ─── 관계 ────────────────────────────────────────────────
    camera = relationship("Camera", back_populates="fatigue_logs")

    # ─── 인덱스 ──────────────────────────────────────────────
    __table_args__ = (
        Index("idx_fatigue_logs_camera_id", "camera_id"),
        Index("idx_fatigue_logs_track_id",  "track_id"),
        Index("idx_fatigue_logs_logged_at", "logged_at"),
    )
