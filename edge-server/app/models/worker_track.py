from sqlalchemy import Integer, Boolean, DateTime, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class WorkerTrack(Base):
    """
    작업자 추적 임시 버퍼.
    TTL: 10분 — tracked_at < NOW() - INTERVAL '10 minutes' AND synced = TRUE 조건으로 삭제.
    """
    __tablename__ = "worker_tracks"

    id:         Mapped[int]  = mapped_column(Integer, primary_key=True, autoincrement=True)
    camera_id:  Mapped[int]  = mapped_column(Integer, ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    track_id:   Mapped[int]  = mapped_column(Integer, nullable=False)   # ByteTrack 임시 ID
    bbox:       Mapped[dict] = mapped_column(JSONB, nullable=False)     # {x, y, w, h}
    keypoints:  Mapped[dict] = mapped_column(JSONB, nullable=False)     # 17개 키포인트
    tracked_at: Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    synced:     Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ─── 관계 ────────────────────────────────────────────────
    camera = relationship("Camera", back_populates="worker_tracks")

    # ─── 인덱스 ──────────────────────────────────────────────
    __table_args__ = (
        Index("idx_worker_tracks_camera_id",  "camera_id"),
        Index("idx_worker_tracks_track_id",   "track_id"),
        Index("idx_worker_tracks_tracked_at", "tracked_at"),
    )
