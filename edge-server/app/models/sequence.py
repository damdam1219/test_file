from sqlalchemy import Integer, Float, String, Text, DateTime, ForeignKey, Index, Enum, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, SaveReasonEnum, UploadStatusEnum


class ActionSequence(Base):
    """
    ST-GCN 학습 데이터 임시 버퍼.
    TTL: 7일 — 클라우드 전송 성공 시 즉시 삭제. 장애 대비 최대 7일 보관.
    """
    __tablename__ = "action_sequences"

    id:                Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    sequence_id:       Mapped[str]   = mapped_column(String(36), unique=True, nullable=False)  # UUID
    camera_id:         Mapped[int]   = mapped_column(Integer, ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    track_id:          Mapped[int]   = mapped_column(Integer, nullable=False)
    timestamp:         Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)

    frame_count:       Mapped[int]   = mapped_column(Integer, nullable=False)
    fps:               Mapped[float] = mapped_column(Float, nullable=False)
    # end_time 없음: timestamp + (frame_count / fps)초로 계산

    skeleton_sequence: Mapped[dict]  = mapped_column(JSONB, nullable=False)   # 프레임별 17개 키포인트
    avg_reba:          Mapped[float] = mapped_column(Float, nullable=False)
    max_reba:          Mapped[int]   = mapped_column(Integer, nullable=False)
    min_reba:          Mapped[int]   = mapped_column(Integer, nullable=False)
    reba_sequence:     Mapped[dict]  = mapped_column(JSONB, nullable=False)   # 프레임별 REBA 점수 배열
    thumbnail:         Mapped[str | None] = mapped_column(Text, nullable=True)  # 중간 프레임 Base64 JPEG (비식별화)
    save_reason:       Mapped[SaveReasonEnum] = mapped_column(Enum(SaveReasonEnum), nullable=False)

    # ─── 관계 ────────────────────────────────────────────────
    camera = relationship("Camera", back_populates="action_sequences")

    # ─── 인덱스 ──────────────────────────────────────────────
    __table_args__ = (
        Index("idx_action_sequences_camera_id", "camera_id"),
        Index("idx_action_sequences_timestamp", "timestamp"),
    )


class UploadQueue(Base):
    """
    오프라인 전송 대기열.
    네트워크 단절 시 적재, 복구 시 자동 재전송. 최대 5회 재시도 후 failed 처리.
    """
    __tablename__ = "upload_queue"

    id:            Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    type:          Mapped[str]   = mapped_column(String(20), nullable=False)   # alert/sequence/reba/fatigue
    payload:       Mapped[str]   = mapped_column(Text, nullable=False)         # JSON 직렬화된 전송 페이로드
    api_key:       Mapped[str]   = mapped_column(String(255), nullable=False)
    retry_count:   Mapped[int]   = mapped_column(Integer, default=0, nullable=False)
    status:        Mapped[UploadStatusEnum] = mapped_column(Enum(UploadStatusEnum), default=UploadStatusEnum.PENDING, nullable=False)
    created_at:    Mapped[object] = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    last_tried_at: Mapped[object | None] = mapped_column(DateTime(timezone=False), nullable=True)

    __table_args__ = (
        Index("idx_upload_queue_status",     "status"),
        Index("idx_upload_queue_created_at", "created_at"),
    )
