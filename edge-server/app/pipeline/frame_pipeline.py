import numpy as np
from app.pipeline.frame_context import FrameContext, WorkerContext
from app.services.analysis.reba_calculator import get_calculator

# COCO 키포인트 이름 순서 (인덱스 0~16)
_COCO_KEYPOINT_NAMES = [
    "nose",
    "left_eye", "right_eye",
    "left_ear", "right_ear",
    "left_shoulder", "right_shoulder",
    "left_elbow", "right_elbow",
    "left_wrist", "right_wrist",
    "left_hip", "right_hip",
    "left_knee", "right_knee",
    "left_ankle", "right_ankle",
]


def _convert_keypoints(keypoints_raw: list[list[float]]) -> list[dict]:
    """
    [[x, y, conf], ...] 형식 → [{"name": ..., "x": ..., "y": ..., "confidence": ...}, ...] 형식 변환

    Args:
        keypoints_raw: YOLO 출력 형식 17개 키포인트 리스트

    Returns:
        REBACalculator가 기대하는 딕셔너리 리스트
    """
    result = []
    for i, kpt in enumerate(keypoints_raw):
        if i >= len(_COCO_KEYPOINT_NAMES):
            break
        x, y, conf = kpt[0], kpt[1], kpt[2] if len(kpt) >= 3 else 0.0
        result.append({
            "name": _COCO_KEYPOINT_NAMES[i],
            "x": float(x),
            "y": float(y),
            "confidence": float(conf),
        })
    return result


def process_frame(camera_id: str, detections: list[dict]) -> FrameContext:
    """
    YOLO 감지 결과 → REBA 계산 → FrameContext 반환
    DB 저장 없음 — 순수 계산만 수행
    """
    calculator = get_calculator()
    ctx = FrameContext(camera_id=camera_id)

    for det in detections:
        keypoints_dict = _convert_keypoints(det["keypoints"])
        reba = calculator.calculate_reba(keypoints_dict)

        worker = WorkerContext(
            track_id   = det["track_id"],
            bbox       = det["bbox"],
            keypoints  = det["keypoints"],
            confidence = det["confidence"],
            reba       = reba,
        )
        ctx.workers.append(worker)

    return ctx
