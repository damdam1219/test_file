"""
일일 분석 리포트 모델

생성 흐름:
  1. 엣지 서버: 하루치 fatigue_logs + alerts 집계 → raw_stats 계산
  2. 클라우드 백엔드: raw_stats를 LLM에 전달 → insights / recommendations 생성
  3. daily_reports 테이블에 저장 (영구 보관 — TTL 없음)

생성 시각: 매일 18:00 KST (기본값, 사용자 설정 가능)
조회: 날짜 기반 항상 조회 가능
"""

import enum
from sqlalchemy import Integer, Float, String, Text, Date, DateTime, Boolean, ForeignKey, Index, Enum, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class ReportStatusEnum(str, enum.Enum):
    PENDING    = "pending"     # 데이터 수집 중 (당일)
    GENERATING = "generating"  # LLM 인사이트 생성 중
    DONE       = "done"        # 완료
    FAILED     = "failed"      # LLM 생성 실패


class DailyReport(Base):
    """
    일일 분석 리포트 — 영구 보관.

    raw_stats: 엣지에서 집계한 수치 (JSONB)
    insights / recommendations: LLM이 생성한 텍스트
    """
    __tablename__ = "daily_reports"

    id:          Mapped[int]  = mapped_column(Integer, primary_key=True, autoincrement=True)
    camera_id:   Mapped[int]  = mapped_column(Integer, ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True)
    report_date: Mapped[object] = mapped_column(Date, nullable=False)               # 리포트 대상 날짜 (KST)
    status:      Mapped[ReportStatusEnum] = mapped_column(
        Enum(ReportStatusEnum), default=ReportStatusEnum.PENDING, nullable=False
    )

    # ─── 집계 통계 (엣지에서 계산) ───────────────────────────
    total_workers:    Mapped[int]   = mapped_column(Integer, default=0, nullable=False)  # 당일 감지된 총 작업자 수
    avg_reba:         Mapped[float | None] = mapped_column(Float, nullable=True)          # 당일 REBA 평균
    peak_reba:        Mapped[int | None]   = mapped_column(Integer, nullable=True)        # 당일 REBA 최고값
    avg_fatigue:      Mapped[float | None] = mapped_column(Float, nullable=True)          # 당일 피로도 평균 %
    peak_fatigue:     Mapped[float | None] = mapped_column(Float, nullable=True)          # 당일 피로도 최고값 %
    alert_count:      Mapped[int]   = mapped_column(Integer, default=0, nullable=False)  # 총 알림 건수
    fatigue_alert_count:    Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # 피로도 알림 건수
    repetition_alert_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # 반복동작 알림 건수

    # ─── 부위별 피로도 평균 (레이더차트용) ───────────────────
    neck_fatigue_avg:      Mapped[float | None] = mapped_column(Float, nullable=True)
    trunk_fatigue_avg:     Mapped[float | None] = mapped_column(Float, nullable=True)
    legs_fatigue_avg:      Mapped[float | None] = mapped_column(Float, nullable=True)
    upper_arm_fatigue_avg: Mapped[float | None] = mapped_column(Float, nullable=True)
    lower_arm_fatigue_avg: Mapped[float | None] = mapped_column(Float, nullable=True)
    wrist_fatigue_avg:     Mapped[float | None] = mapped_column(Float, nullable=True)

    # ─── 시간대별 피로도 추이 (JSONB) ────────────────────────
    # [{"hour": 9, "avg_fatigue": 55.2}, {"hour": 10, "avg_fatigue": 63.1}, ...]
    fatigue_trend:    Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # ─── 위험 자세 패턴 TOP5 (JSONB) ─────────────────────────
    # [{"joints": ["trunk","neck"], "count": 145, "avg_reba": 9.2}, ...]
    posture_patterns: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # ─── 작업자별 요약 (JSONB) ───────────────────────────────
    # [{"track_id": 3, "avg_reba": 8.1, "avg_fatigue": 72.0, "weak_joint": "trunk"}, ...]
    worker_summaries: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # ─── 알림 이력 스냅샷 (대시보드 알림 조회용) ─────────────
    # alerts TTL 삭제 후에도 대시보드에서 날짜별 조회 가능하도록 스냅샷 보관
    # [
    #   {
    #     "alert_type": "fatigue", "alert_level": "danger",
    #     "track_id": 3, "message": "...", "timestamp": "2026-03-31T10:23:11",
    #     "zone": "A", "fatigue_pct": 85.2, "primary_body_part": "trunk"
    #   },
    #   {
    #     "alert_type": "repetition", "alert_level": "warning",
    #     "track_id": 5, "message": "...", "timestamp": "2026-03-31T14:11:05",
    #     "zone": "B", "repetition_count": 24, "body_part": "upper_arm"
    #   }
    # ]
    alert_snapshots:  Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # ─── LLM 인사이트 (클라우드에서 채워짐) ──────────────────
    # ["오전 10시~11시 허리 부하 집중", ...]
    insights:         Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    # ["작업대 높이 조정 권장", ...]
    recommendations:  Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # ─── 메타 ────────────────────────────────────────────────
    generated_at: Mapped[object | None] = mapped_column(DateTime(timezone=False), nullable=True)  # 리포트 완료 시각
    llm_model:    Mapped[str | None]    = mapped_column(String(100), nullable=True)               # 사용된 LLM 모델명
    uploaded:     Mapped[bool]          = mapped_column(Boolean, default=False, nullable=False)   # 클라우드 전송 여부
    created_at:   Mapped[object]        = mapped_column(DateTime(timezone=False), server_default=func.now(), nullable=False)

    # ─── 관계 ────────────────────────────────────────────────
    camera = relationship("Camera", back_populates="daily_reports")

    # ─── 인덱스 ──────────────────────────────────────────────
    __table_args__ = (
        Index("idx_daily_reports_date",      "report_date"),
        Index("idx_daily_reports_camera_id", "camera_id"),
    )
