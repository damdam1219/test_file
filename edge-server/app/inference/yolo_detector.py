import cv2
import numpy as np
from ultralytics import YOLO

from app.config import settings

# ─── 17개 키포인트 연결 쌍 (스켈레톤 라인) ──────────────────
_SKELETON = [
    (0, 1), (0, 2),           # 코 → 눈
    (1, 3), (2, 4),           # 눈 → 귀
    (5, 6),                   # 어깨
    (5, 7), (7, 9),           # 왼팔
    (6, 8), (8, 10),          # 오른팔
    (5, 11), (6, 12),         # 어깨 → 골반
    (11, 12),                 # 골반
    (11, 13), (13, 15),       # 왼다리
    (12, 14), (14, 16),       # 오른다리
]

_KP_COLOR  = (0, 255, 0)      # 키포인트 색 (초록)
_LINE_COLOR = (255, 165, 0)   # 스켈레톤 선 색 (주황)
_BOX_COLOR  = (0, 200, 255)   # 바운딩 박스 색 (하늘)
_TEXT_COLOR = (255, 255, 255) # 텍스트 색 (흰색)


class YoloDetector:
    def __init__(self) -> None:
        self._model = YOLO(settings.YOLO_MODEL_PATH)
        self._model.to(settings.YOLO_DEVICE)

    def detect(self, frame: np.ndarray) -> list[dict]:
        """
        프레임에서 사람 감지 + 키포인트 추출.
        반환: [{ "track_id": int, "bbox": [x,y,w,h], "keypoints": [[x,y,conf], ...] }, ...]
        """
        results = self._model.track(
            frame,
            persist=True,
            conf=settings.YOLO_CONFIDENCE,
            classes=[0],        # 0 = person
            verbose=False,
        )

        detections = []
        result = results[0]

        if result.boxes is None or len(result.boxes) == 0:
            return detections

        boxes = result.boxes
        kps_data = result.keypoints

        for i, box in enumerate(boxes):
            # track_id (없으면 -1)
            track_id = int(box.id[0]) if box.id is not None else -1

            # 바운딩 박스 [x, y, w, h]
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            bbox = [int(x1), int(y1), int(x2 - x1), int(y2 - y1)]

            # 키포인트 17개 [[x, y, conf], ...]
            keypoints = []
            if kps_data is not None and i < len(kps_data.data):
                for kp in kps_data.data[i]:
                    keypoints.append([float(kp[0]), float(kp[1]), float(kp[2])])

            detections.append({
                "track_id": track_id,
                "bbox": bbox,
                "keypoints": keypoints,
                "confidence": round(float(box.conf[0]), 2),
            })

        return detections

    def draw(self, frame: np.ndarray, detections: list[dict]) -> np.ndarray:
        """감지 결과 + REBA 결과를 프레임 위에 시각화해서 반환"""
        out = frame.copy()

        for det in detections:
            x, y, w, h = det["bbox"]
            track_id   = det["track_id"]
            kps        = det["keypoints"]
            conf       = det.get("confidence", 0.0)
            reba       = det.get("reba")       # RebaResult or None

            # REBA 위험 등급에 따라 박스 색상 변경
            if reba is not None:
                color_map = {
                    "LOW":       (0, 255, 0),     # 초록
                    "MEDIUM":    (0, 200, 255),   # 하늘
                    "HIGH":      (0, 100, 255),   # 주황
                    "VERY_HIGH": (0, 0, 255),     # 빨강
                }
                box_color = color_map.get(reba.risk_level, (0, 200, 255))
            else:
                box_color = (180, 180, 180)       # 회색 — REBA 계산 불가

            # 바운딩 박스
            cv2.rectangle(out, (x, y), (x + w, y + h), box_color, 2)

            # 상단 라벨: ID + 신뢰도
            label = f"ID:{track_id}  {int(conf * 100)}%"
            cv2.putText(out, label, (x, y - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, _TEXT_COLOR, 2)

            # REBA 점수 + 등급 표시
            if reba is not None:
                reba_label = f"REBA:{reba.score} {reba.risk_level}"
                cv2.putText(out, reba_label, (x + 4, y + 18),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, box_color, 2)

                # 관절 각도 (박스 안 하단)
                angle_label = (
                    f"N:{reba.joint_angles['neck']}  "
                    f"T:{reba.joint_angles['trunk']}  "
                    f"UA:{reba.joint_angles['upper_arm']}"
                )
                cv2.putText(out, angle_label, (x + 4, y + 36),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

            # 좌표
            coord_label = f"x:{x} y:{y} w:{w} h:{h}"
            cv2.putText(out, coord_label, (x + 4, y + h - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

            # 스켈레톤 라인
            for a, b in _SKELETON:
                if a >= len(kps) or b >= len(kps):
                    continue
                xa, ya, ca = kps[a]
                xb, yb, cb = kps[b]
                if ca < 0.3 or cb < 0.3:
                    continue
                cv2.line(out, (int(xa), int(ya)), (int(xb), int(yb)), _LINE_COLOR, 2)

            # 키포인트 점
            for kx, ky, kc in kps:
                if kc < 0.3:
                    continue
                cv2.circle(out, (int(kx), int(ky)), 4, _KP_COLOR, -1)

        return out


# 싱글톤
_detector: YoloDetector | None = None


def get_detector() -> YoloDetector:
    global _detector
    if _detector is None:
        _detector = YoloDetector()
    return _detector
