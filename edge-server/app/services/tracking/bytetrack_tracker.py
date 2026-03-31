"""
ByteTrack 기반 작업자 추적기
YOLO bbox를 받아 프레임 간 동일 인물에게 일관된 track_id 부여

ByteTrack 핵심 아이디어:
- 1차 매칭: 고신뢰도(HIGH_THRESH 이상) 감지 → 기존 트랙과 IoU 매칭
- 2차 매칭: 저신뢰도(LOW_THRESH ~ HIGH_THRESH) 감지 → 1차에서 못 찾은 트랙과 재매칭
- 트랙 유실: MATCH_THRESH 이하 매칭 or 감지 없음 → lost 상태로 MAX_LOST 프레임 대기
- 트랙 삭제: MAX_LOST 초과 → 트랙 완전 삭제
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional
import logging

from app.config import settings

logger = logging.getLogger(__name__)


# ─── 트랙 상태 ──────────────────────────────────────────────
class TrackState:
    TRACKED = "tracked"   # 현재 프레임에서 매칭됨
    LOST    = "lost"      # 최근 프레임에서 감지 안 됨 (대기 중)


@dataclass
class Track:
    """단일 작업자 트랙"""
    track_id:   int
    bbox:       list        # [x, y, w, h]
    confidence: float
    state:      str = TrackState.TRACKED
    lost_count: int = 0     # 연속으로 감지 안 된 프레임 수
    keypoints:  list = field(default_factory=list)


def _iou(box1: list, box2: list) -> float:
    """
    두 bbox의 IoU 계산
    bbox 형식: [x, y, w, h]
    """
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2

    # 교차 영역
    ix = max(0, min(x1 + w1, x2 + w2) - max(x1, x2))
    iy = max(0, min(y1 + h1, y2 + h2) - max(y1, y2))
    intersection = ix * iy

    union = w1 * h1 + w2 * h2 - intersection
    if union <= 0:
        return 0.0
    return intersection / union


def _iou_matrix(tracks: List[Track], detections: list) -> np.ndarray:
    """
    트랙 × 감지 IoU 행렬 계산
    Returns: (len(tracks), len(detections)) ndarray
    """
    matrix = np.zeros((len(tracks), len(detections)), dtype=np.float32)
    for i, trk in enumerate(tracks):
        for j, det in enumerate(detections):
            matrix[i, j] = _iou(trk.bbox, det["bbox"])
    return matrix


def _greedy_match(cost_matrix: np.ndarray, thresh: float):
    """
    비용 행렬 기반 greedy 매칭
    cost = 1 - IoU (낮을수록 좋음)
    thresh: 이 비용 이하만 매칭 허용 (= IoU >= 1 - thresh)

    Returns:
        matched:   [(track_idx, det_idx), ...]
        unmatched_tracks: [track_idx, ...]
        unmatched_dets:   [det_idx, ...]
    """
    if cost_matrix.size == 0:
        return [], list(range(cost_matrix.shape[0])), list(range(cost_matrix.shape[1]))

    matched_tracks = set()
    matched_dets   = set()
    matched        = []

    # 비용 오름차순 정렬
    indices = np.dstack(np.unravel_index(np.argsort(cost_matrix.ravel()), cost_matrix.shape))[0]
    for t_idx, d_idx in indices:
        if cost_matrix[t_idx, d_idx] > thresh:
            break
        if t_idx in matched_tracks or d_idx in matched_dets:
            continue
        matched.append((int(t_idx), int(d_idx)))
        matched_tracks.add(t_idx)
        matched_dets.add(d_idx)

    unmatched_tracks = [i for i in range(cost_matrix.shape[0]) if i not in matched_tracks]
    unmatched_dets   = [i for i in range(cost_matrix.shape[1]) if i not in matched_dets]
    return matched, unmatched_tracks, unmatched_dets


class ByteTracker:
    """
    ByteTrack 추적기

    사용법:
        tracker = ByteTracker()
        tracked = tracker.update(detections)  # 매 프레임 호출
        # tracked: [{"track_id": int, "bbox": [...], "confidence": float, "keypoints": [...]}, ...]
    """

    def __init__(self):
        self._tracks:   List[Track] = []
        self._next_id:  int = 1

        # config.py 에서 임계값 로드
        self._high_thresh  = settings.TRACK_HIGH_THRESH
        self._low_thresh   = settings.TRACK_LOW_THRESH
        self._match_thresh = settings.TRACK_MATCH_THRESH   # IoU 임계값
        self._max_lost     = settings.TRACK_MAX_LOST

    def update(self, detections: list) -> list:
        """
        프레임 업데이트 — 감지 결과를 받아 track_id 부여 후 반환

        Args:
            detections: [{"bbox": [x,y,w,h], "confidence": float, "keypoints": [...], ...}, ...]

        Returns:
            tracked: [{"track_id": int, "bbox": [...], "confidence": float, "keypoints": [...],
                       "bbox_orig": [...], ...원본 det 필드}, ...]
        """
        # 신뢰도 기준으로 분리
        high_dets = [d for d in detections if d["confidence"] >= self._high_thresh]
        low_dets  = [d for d in detections if self._low_thresh <= d["confidence"] < self._high_thresh]

        active_tracks = [t for t in self._tracks if t.state == TrackState.TRACKED]
        lost_tracks   = [t for t in self._tracks if t.state == TrackState.LOST]

        # ── 1차 매칭: 활성 트랙 × 고신뢰도 감지 ────────────
        matched1, unmatched_trk1, unmatched_det1 = [], list(range(len(active_tracks))), list(range(len(high_dets)))
        if active_tracks and high_dets:
            iou_mat = _iou_matrix(active_tracks, high_dets)
            cost_mat = 1.0 - iou_mat
            matched1, unmatched_trk1, unmatched_det1 = _greedy_match(cost_mat, 1.0 - self._match_thresh)

        for t_idx, d_idx in matched1:
            trk = active_tracks[t_idx]
            det = high_dets[d_idx]
            trk.bbox       = det["bbox"]
            trk.confidence = det["confidence"]
            trk.keypoints  = det.get("keypoints", [])
            trk.lost_count = 0
            trk.state      = TrackState.TRACKED

        # ── 2차 매칭: 미매칭 활성 트랙 × 저신뢰도 감지 ─────
        remain_tracks = [active_tracks[i] for i in unmatched_trk1]
        matched2, unmatched_trk2, unmatched_det2 = [], list(range(len(remain_tracks))), list(range(len(low_dets)))
        if remain_tracks and low_dets:
            iou_mat2 = _iou_matrix(remain_tracks, low_dets)
            cost_mat2 = 1.0 - iou_mat2
            matched2, unmatched_trk2, unmatched_det2 = _greedy_match(cost_mat2, 1.0 - self._match_thresh)

        for t_idx, d_idx in matched2:
            trk = remain_tracks[t_idx]
            det = low_dets[d_idx]
            trk.bbox       = det["bbox"]
            trk.confidence = det["confidence"]
            trk.keypoints  = det.get("keypoints", [])
            trk.lost_count = 0
            trk.state      = TrackState.TRACKED

        # ── 3차 매칭: lost 트랙 × 미매칭 고신뢰도 감지 ─────
        remain_high_dets = [high_dets[i] for i in unmatched_det1]
        matched3, _, unmatched_det3 = [], [], list(range(len(remain_high_dets)))
        if lost_tracks and remain_high_dets:
            iou_mat3 = _iou_matrix(lost_tracks, remain_high_dets)
            cost_mat3 = 1.0 - iou_mat3
            matched3, _, unmatched_det3 = _greedy_match(cost_mat3, 1.0 - self._match_thresh)

        for t_idx, d_idx in matched3:
            trk = lost_tracks[t_idx]
            det = remain_high_dets[d_idx]
            trk.bbox       = det["bbox"]
            trk.confidence = det["confidence"]
            trk.keypoints  = det.get("keypoints", [])
            trk.lost_count = 0
            trk.state      = TrackState.TRACKED

        # ── 매칭 안 된 활성 트랙 → lost 처리 ───────────────
        still_unmatched = set(i for i, _ in [(i, remain_tracks[i]) for i in unmatched_trk2])
        for t_idx in unmatched_trk2:
            trk = remain_tracks[t_idx]
            trk.lost_count += 1
            trk.state = TrackState.LOST  # lost 상태로 전환, max_lost 초과 시 삭제됨

        # ── 새 트랙 생성: 3차에서도 매칭 안 된 고신뢰도 감지
        for d_idx in unmatched_det3:
            det = remain_high_dets[d_idx]
            new_track = Track(
                track_id   = self._next_id,
                bbox       = det["bbox"],
                confidence = det["confidence"],
                keypoints  = det.get("keypoints", []),
            )
            self._tracks.append(new_track)
            self._next_id += 1

        # ── 오래된 lost 트랙 삭제 ───────────────────────────
        self._tracks = [t for t in self._tracks if not (t.state == TrackState.LOST and t.lost_count > self._max_lost)]

        # ── 결과 반환: 현재 TRACKED 상태인 트랙만 ───────────
        result = []
        for trk in self._tracks:
            if trk.state == TrackState.TRACKED:
                result.append({
                    "track_id":   trk.track_id,
                    "bbox":       trk.bbox,
                    "confidence": trk.confidence,
                    "keypoints":  trk.keypoints,
                })

        return result

    def reset(self):
        """트랙 전체 초기화"""
        self._tracks  = []
        self._next_id = 1


# ─── 카메라별 싱글톤 ────────────────────────────────────────
_trackers: dict[str, ByteTracker] = {}


def get_tracker(camera_id: str) -> ByteTracker:
    """카메라 ID별 ByteTracker 싱글톤 반환"""
    if camera_id not in _trackers:
        _trackers[camera_id] = ByteTracker()
        logger.info(f"ByteTracker initialized for camera: {camera_id}")
    return _trackers[camera_id]
