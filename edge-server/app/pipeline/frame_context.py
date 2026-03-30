from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RebaResult:
    """REBA 계산 결과"""
    score: int                      # 1~15
    risk_level: str                 # LOW / MEDIUM / HIGH / VERY_HIGH
    neck_score: int
    trunk_score: int
    legs_score: int
    upper_arm_score: int
    lower_arm_score: int
    wrist_score: int
    score_a: int                    # 목+몸통+다리 합산
    score_b: int                    # 상완+전완+손목 합산
    joint_angles: dict              # 관절 각도 원본


@dataclass
class WorkerContext:
    """작업자 1명의 프레임 처리 결과"""
    track_id: int
    bbox: list[int]                 # [x, y, w, h]
    keypoints: list[list[float]]    # 17개 [[x, y, conf], ...]
    confidence: float               # YOLO 감지 신뢰도
    reba: RebaResult | None = None  # REBA 계산 결과 (키포인트 불충분 시 None)


@dataclass
class FrameContext:
    """프레임 1장의 전체 처리 결과"""
    camera_id: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    workers: list[WorkerContext] = field(default_factory=list)

    @property
    def worker_count(self) -> int:
        return len(self.workers)
