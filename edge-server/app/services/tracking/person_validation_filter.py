"""
작업자 감지 유효성 필터
YOLO 감지 결과에서 노이즈/불완전한 감지를 제거

제거 조건 (config.py 에서 임계값 조절):
1. confidence 낮음          → PERSON_MIN_CONFIDENCE 이하
2. bbox 면적 너무 작음       → PERSON_MIN_BBOX_AREA 이하 (멀리 있는 작은 물체)
3. 유효 키포인트 부족        → PERSON_MIN_KEYPOINTS 이하 (자세 계산 불가)
4. 화면 가장자리에 걸림      → PERSON_BORDER_MARGIN 이내 (절반만 보이는 사람)
"""

import logging
from app.config import settings

logger = logging.getLogger(__name__)


def filter_detections(
    detections: list[dict],
    frame_width: int,
    frame_height: int,
) -> list[dict]:
    """
    유효하지 않은 감지 제거

    Args:
        detections:   YOLO 감지 결과 [{"bbox": [x,y,w,h], "confidence": float, "keypoints": [...], ...}]
        frame_width:  프레임 너비 (px)
        frame_height: 프레임 높이 (px)

    Returns:
        유효한 감지만 필터링된 리스트
    """
    valid = []
    margin = settings.PERSON_BORDER_MARGIN

    for det in detections:
        # 0. track_id 미할당(-1) 제거 — ByteTrack이 아직 ID를 부여하지 못한 감지
        if det.get("track_id", -1) < 0:
            continue

        # 1. 신뢰도 필터
        if det.get("confidence", 0.0) < settings.PERSON_MIN_CONFIDENCE:
            continue

        # 2. bbox 면적 필터
        x, y, w, h = det.get("bbox", [0, 0, 0, 0])
        if w * h < settings.PERSON_MIN_BBOX_AREA:
            continue

        # 3. 화면 가장자리 필터 (bbox 중심이 경계 안쪽에 있으면 통과)
        # bbox 전체가 margin 안에 완전히 들어가는 극단적 경우만 제거
        cx = x + w / 2
        cy = y + h / 2
        if cx < margin or cy < margin:
            continue
        if cx > (frame_width - margin) or cy > (frame_height - margin):
            continue

        # 4. 유효 키포인트 수 필터
        keypoints = det.get("keypoints", [])
        valid_kp_count = sum(
            1 for kp in keypoints
            if (kp[2] if len(kp) >= 3 else 0.0) >= 0.3  # confidence >= 0.3
        )
        if valid_kp_count < settings.PERSON_MIN_KEYPOINTS:
            continue

        valid.append(det)

    removed = len(detections) - len(valid)
    if removed > 0:
        logger.debug(f"PersonValidationFilter: {removed}/{len(detections)} 감지 제거")

    return valid
