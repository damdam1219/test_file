from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class WorkerContext:
    """작업자 1명의 프레임 처리 결과"""
    track_id: int
    bbox: list[int]                 # [x, y, w, h]
    keypoints: list[list[float]]    # 17개 [[x, y, conf], ...]
    confidence: float               # YOLO 감지 신뢰도
    reba: dict | None = None        # REBA 계산 결과 dict (키포인트 불충분 시 None)


@dataclass
class FrameContext:
    """프레임 1장의 전체 처리 결과"""
    camera_id: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    workers: list[WorkerContext] = field(default_factory=list)

    @property
    def worker_count(self) -> int:
        return len(self.workers)

    @property
    def avg_reba_score(self) -> float:
        """REBA 결과가 있는 workers의 reba_score 평균 (없으면 0)"""
        scores = [
            w.reba["reba_score"]
            for w in self.workers
            if w.reba is not None and "reba_score" in w.reba
        ]
        return sum(scores) / len(scores) if scores else 0.0
