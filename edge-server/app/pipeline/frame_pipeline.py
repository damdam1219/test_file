import numpy as np
from app.pipeline.frame_context import FrameContext, WorkerContext
from app.services.analysis.reba_calculator import calculate_reba


def process_frame(camera_id: str, detections: list[dict]) -> FrameContext:
    """
    YOLO 감지 결과 → REBA 계산 → FrameContext 반환
    DB 저장 없음 — 순수 계산만 수행
    """
    ctx = FrameContext(camera_id=camera_id)

    for det in detections:
        reba = calculate_reba(det["keypoints"])

        worker = WorkerContext(
            track_id   = det["track_id"],
            bbox       = det["bbox"],
            keypoints  = det["keypoints"],
            confidence = det["confidence"],
            reba       = reba,
        )
        ctx.workers.append(worker)

    return ctx
