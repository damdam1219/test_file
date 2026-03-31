"""
반복동작 감지기 (Repetitive Motion Detector)
DTW (Dynamic Time Warping) 기반 패턴 매칭
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from collections import deque
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class RepetitionDetector:
    """
    DTW 기반 반복동작 감지기

    프로세스:
    1. 프레임 입력 → 각도 벡터 추출 (7차원)
    2. 버퍼에 추가 (최대 300프레임)
    3. 버퍼가 60프레임 이상이면 감지 시작
    4. 현재 윈도우 (최근 30프레임) 추출
    5. 과거 윈도우들과 DTW 비교
    6. 최소 DTW 거리 < 8.0 → 반복 패턴 감지
    7. 반복 횟수 확인 → 5회/10회 알림
    """

    # 파라미터
    WINDOW_SIZE = 30  # 윈도우 크기 (프레임)
    BUFFER_SIZE = 300  # 최대 버퍼 크기 (프레임)
    MIN_BUFFER_SIZE = 90  # 최소 버퍼 크기 (과거 윈도우와 비교 가능해야 함: 2*WINDOW_SIZE 이상)

    # DTW 임계값
    # 7차원 정규화 벡터 기준 이론적 최대값 ≈ 5.29 (√28 / 30프레임)
    # 실제 범위: 0.0 ~ 5.29
    DTW_THRESHOLD = 2.5    # 반복 감지 임계값 (이전: 8.0 → 실제 범위 초과값이었음)
    DTW_STRONG_MATCH = 1.5  # 강한 매칭 임계값 (이전: 5.0 → 즉시 카운트)

    # 연속 매칭 기준
    CONSECUTIVE_MATCH_THRESHOLD = 2  # 연속 매칭 횟수

    # 반복 횟수 기준 — config.py 에서 가져옴
    from app.config import settings as _s
    WARNING_THRESHOLD = _s.REPETITION_WARNING_COUNT
    DANGER_THRESHOLD  = _s.REPETITION_DANGER_COUNT

    # 반복 카운트 리셋 기준: 마지막 매칭 이후 이 시간(초) 동안 매칭 없으면 카운트 초기화
    REPETITION_RESET_SECONDS = 300.0  # 5분 (프론트 쿨다운과 동일)

    def __init__(self):
        """초기화"""
        # 작업자별 상태
        # {worker_id: {
        #     "buffer": deque,  # 각도 벡터 버퍼
        #     "repetition_count": int,  # 반복 횟수
        #     "consecutive_matches": int,  # 연속 매칭 횟수
        #     "last_match_time": datetime,  # 마지막 매칭 시간
        #     "pattern_start_time": datetime,  # 패턴 시작 시간
        #     "best_similarity": float,  # 최고 유사도
        #     "last_alert_time": datetime | None,  # 마지막 알림 발송 시간
        #     "last_alert_level": str | None  # 마지막 알림 레벨 (warning/danger)
        # }}
        self.worker_states: Dict[int, Dict] = {}
        self.ALERT_COOLDOWN_SECONDS = 300.0  # 5분 쿨다운

    def extract_angle_vector(self, joint_angles: Dict) -> Optional[np.ndarray]:
        """
        관절 각도에서 7차원 벡터 추출 (REBA joint_angles와 매핑)

        REBA 출력 키: neck_angle, trunk_angle, upper_arm_angle_left/right,
                     lower_arm_angle_left/right, legs_angle_left/right

        Returns:
            7차원 numpy 배열 [목, 몸통, 좌어깨, 우어깨, 좌팔꿈치, 우팔꿈치, 무릎]
        """
        try:
            if not joint_angles:
                return None

            # REBA joint_angles 키 → 7차원 매핑
            neck = joint_angles.get("neck_angle", 0.0)
            trunk = joint_angles.get("trunk_angle", 0.0)
            upper_l = joint_angles.get("upper_arm_angle_left", 0.0)
            upper_r = joint_angles.get("upper_arm_angle_right", 0.0)
            lower_l = joint_angles.get("lower_arm_angle_left", 0.0)
            lower_r = joint_angles.get("lower_arm_angle_right", 0.0)
            legs_l = joint_angles.get("legs_angle_left", 0.0)
            legs_r = joint_angles.get("legs_angle_right", 0.0)
            legs = (legs_l + legs_r) / 2.0 if (legs_l or legs_r) else joint_angles.get("legs_angle", 0.0)

            angles = [neck, trunk, upper_l, upper_r, lower_l, lower_r, legs]

            # 정규화 (0~360 → -1~1 근사, 일반 각도 범위 고려)
            normalized = np.array(angles, dtype=np.float64) / 180.0
            normalized = np.clip(normalized, -1.0, 1.0)

            return normalized

        except Exception as e:
            logger.error(f"Failed to extract angle vector: {e}")
            return None

    # 반복동작 유형 (분류용)
    REPETITION_TYPES = {
        "arm_dominant": "팔_반복",       # 상완/전완 변동 큼
        "trunk_dominant": "몸통_반복",   # 몸통 변동 큼 (리프팅 등)
        "wrist_dominant": "손목_반복",   # 전완 변동 큼 (조립 등)
        "squat_dominant": "쪼그림_반복", # 무릎 변동 큼
        "neck_dominant": "목_반복",      # 목 변동 큼
        "mixed": "복합_반복",            # 여러 부위 동시
    }

    def classify_repetition_type(self, window: np.ndarray) -> Tuple[str, str]:
        """
        윈도우 내 각도 변동 패턴으로 반복 유형 분류

        Args:
            window: (WINDOW_SIZE, 7) 각도 벡터 시퀀스
                [neck, trunk, upper_l, upper_r, lower_l, lower_r, legs]

        Returns:
            (분류키, 한글명)
        """
        if window is None or len(window) < 5:
            return "mixed", self.REPETITION_TYPES["mixed"]

        # 축별 분산 (0:목 1:몸통 2:좌어깨 3:우어깨 4:좌팔꿈치 5:우팔꿈치 6:무릎)
        variances = np.var(window, axis=0)
        thresh = 0.01  # 최소 변동 임계값

        neck_var = float(variances[0])
        trunk_var = float(variances[1])
        upper_arm_var = max(float(variances[2]), float(variances[3]))
        lower_arm_var = max(float(variances[4]), float(variances[5]))
        legs_var = float(variances[6])

        # 최대 분산인 부위 기준으로 분류
        max_var = max(neck_var, trunk_var, upper_arm_var, lower_arm_var, legs_var)
        if max_var < thresh:
            return "mixed", self.REPETITION_TYPES["mixed"]

        if legs_var == max_var and legs_var > thresh:
            return "squat_dominant", self.REPETITION_TYPES["squat_dominant"]
        if trunk_var == max_var and trunk_var > thresh:
            return "trunk_dominant", self.REPETITION_TYPES["trunk_dominant"]
        if neck_var == max_var and neck_var > thresh:
            return "neck_dominant", self.REPETITION_TYPES["neck_dominant"]
        if lower_arm_var >= upper_arm_var and (lower_arm_var > thresh or upper_arm_var > thresh):
            return "wrist_dominant", self.REPETITION_TYPES["wrist_dominant"]
        if upper_arm_var > thresh or lower_arm_var > thresh:
            return "arm_dominant", self.REPETITION_TYPES["arm_dominant"]
        return "mixed", self.REPETITION_TYPES["mixed"]

    def calculate_dtw_distance(
        self,
        seq1: np.ndarray,
        seq2: np.ndarray
    ) -> float:
        """
        DTW (Dynamic Time Warping) 거리 계산 — numpy 벡터화 구현

        Python 이중 for loop 대비 약 10배 이상 빠름.
        cost matrix를 numpy 브로드캐스팅으로 한 번에 계산 후
        DP는 row 단위로 진행 (GIL 점유 시간 대폭 감소).

        Args:
            seq1: 시퀀스 1 (window_size, 7)
            seq2: 시퀀스 2 (window_size, 7)

        Returns:
            정규화된 DTW 거리 (낮을수록 유사)
        """
        n, m = len(seq1), len(seq2)

        # cost matrix: (n, m) — 브로드캐스팅으로 전체 유클리드 거리 한 번에 계산
        # seq1[:, None, :] shape: (n, 1, 7)
        # seq2[None, :, :] shape: (1, m, 7)
        cost = np.linalg.norm(seq1[:, None, :] - seq2[None, :, :], axis=2)  # (n, m)

        # DTW DP: (n+1, m+1), 첫 행/열은 inf로 초기화
        dtw = np.full((n + 1, m + 1), np.inf)
        dtw[0, 0] = 0.0

        # row 단위 반복 (Python loop이지만 내부 연산은 numpy)
        for i in range(1, n + 1):
            prev_row = dtw[i - 1]  # 이전 행 참조
            cur_row = dtw[i]
            for j in range(1, m + 1):
                cur_row[j] = cost[i - 1, j - 1] + min(
                    prev_row[j],      # 삽입
                    cur_row[j - 1],   # 삭제
                    prev_row[j - 1]   # 매칭
                )

        return float(dtw[n, m]) / max(n, m)

    def update(
        self,
        worker_id: int,
        joint_angles: Dict,
        timestamp: datetime
    ) -> Optional[Dict]:
        """
        프레임 업데이트 및 반복동작 감지

        Args:
            worker_id: 작업자 ID
            joint_angles: 관절 각도
            timestamp: 현재 시간

        Returns:
            반복동작 감지 시 정보 딕셔너리, 아니면 None
            {
                "repetition_count": int,
                "pattern_duration": float (초),
                "similarity": float (0~1),
                "alert_level": "warning" | "danger" | None
            }
        """
        # 작업자 상태 초기화
        if worker_id not in self.worker_states:
            self.worker_states[worker_id] = {
                "buffer": deque(maxlen=self.BUFFER_SIZE),
                "repetition_count": 0,
                "consecutive_matches": 0,
                "last_match_time": None,
                "pattern_start_time": timestamp,
                "best_similarity": 0.0,
                "last_alert_time": None,
                "last_alert_level": None
            }

        state = self.worker_states[worker_id]

        # 각도 벡터 추출
        angle_vector = self.extract_angle_vector(joint_angles)
        if angle_vector is None:
            return None

        # 버퍼에 추가
        state["buffer"].append(angle_vector)

        # 최소 버퍼 크기 미달 시 대기
        if len(state["buffer"]) < self.MIN_BUFFER_SIZE:
            return None

        # 현재 윈도우 (최근 30프레임)
        current_window = np.array(list(state["buffer"])[-self.WINDOW_SIZE:])

        # 과거 윈도우들과 DTW 비교
        min_distance = float('inf')
        best_match_idx = -1

        # 버퍼 시작부터 (현재 윈도우 이전까지)
        buffer_array = np.array(list(state["buffer"]))
        num_past_windows = len(buffer_array) - self.WINDOW_SIZE

        for i in range(0, num_past_windows - self.WINDOW_SIZE, self.WINDOW_SIZE // 2):
            # 과거 윈도우 추출 (50% 오버랩)
            past_window = buffer_array[i:i + self.WINDOW_SIZE]

            if len(past_window) < self.WINDOW_SIZE:
                continue

            # DTW 거리 계산
            distance = self.calculate_dtw_distance(current_window, past_window)

            if distance < min_distance:
                min_distance = distance
                best_match_idx = i

        # 유사도 (0~1, 1이 가장 유사)
        # 이론적 최대 DTW 거리 ≈ 5.29 기준으로 정규화
        similarity = max(0.0, 1.0 - (min_distance / 5.29))

        # 반복 패턴 감지
        if min_distance < self.DTW_THRESHOLD:
            # 강한 매칭 (즉시 카운트)
            if min_distance < self.DTW_STRONG_MATCH:
                state["repetition_count"] += 1
                state["consecutive_matches"] = 0  # 리셋
                state["last_match_time"] = timestamp
                logger.info(
                    f"Worker {worker_id}: Strong match detected "
                    f"(distance={min_distance:.2f}, count={state['repetition_count']})"
                )

            # 약한 매칭 (연속 2회 이상)
            else:
                state["consecutive_matches"] += 1

                if state["consecutive_matches"] >= self.CONSECUTIVE_MATCH_THRESHOLD:
                    state["repetition_count"] += 1
                    state["consecutive_matches"] = 0
                    state["last_match_time"] = timestamp
                    logger.info(
                        f"Worker {worker_id}: Consecutive match confirmed "
                        f"(distance={min_distance:.2f}, count={state['repetition_count']})"
                    )

            # 최고 유사도 갱신
            if similarity > state["best_similarity"]:
                state["best_similarity"] = similarity

        else:
            # 매칭 실패 → 연속 매칭 리셋
            state["consecutive_matches"] = 0

        # 비활성 타임아웃: 마지막 매칭 이후 REPETITION_RESET_SECONDS 경과 시 카운트 초기화
        if state["last_match_time"] is not None:
            inactive_secs = (timestamp - state["last_match_time"]).total_seconds()
            if inactive_secs > self.REPETITION_RESET_SECONDS:
                if state["repetition_count"] > 0:
                    logger.info(
                        f"Worker {worker_id}: 반복동작 비활성 {inactive_secs:.0f}s "
                        f"— 카운트 리셋 ({state['repetition_count']}→0)"
                    )
                state["repetition_count"] = 0
                state["best_similarity"] = 0.0
                state["pattern_start_time"] = timestamp

        # 알림 수준 결정 (쿨다운 적용)
        alert_level = None
        current_level = None
        
        if state["repetition_count"] >= self.DANGER_THRESHOLD:
            current_level = "danger"
        elif state["repetition_count"] >= self.WARNING_THRESHOLD:
            current_level = "warning"

        # 쿨다운 체크: 같은 레벨 알림은 5분에 1번만
        if current_level is not None:
            last_alert_time = state["last_alert_time"]
            last_alert_level = state["last_alert_level"]
            
            should_alert = False
            
            # 첫 알림이거나, 레벨이 상승한 경우 (warning → danger)
            if last_alert_time is None or last_alert_level != current_level:
                should_alert = True
            # 같은 레벨이지만 쿨다운 경과
            elif (timestamp - last_alert_time).total_seconds() >= self.ALERT_COOLDOWN_SECONDS:
                should_alert = True
            
            if should_alert:
                alert_level = current_level
                state["last_alert_time"] = timestamp
                state["last_alert_level"] = current_level
                logger.info(f"Worker {worker_id}: Repetition alert sent ({current_level}, count={state['repetition_count']})")

        # 반복동작 감지 시 정보 반환 (유형 분류 포함)
        if state["repetition_count"] > 0:
            pattern_duration = (timestamp - state["pattern_start_time"]).total_seconds()
            rep_type, rep_type_name = self.classify_repetition_type(current_window)

            return {
                "repetition_count": state["repetition_count"],
                "pattern_duration": pattern_duration,
                "similarity": similarity,
                "alert_level": alert_level,  # 쿨다운 적용된 alert_level
                "min_distance": min_distance,
                "repetition_type": rep_type,
                "repetition_type_name": rep_type_name,
            }

        return None

    def reset_worker(self, worker_id: int):
        """작업자 상태 초기화"""
        if worker_id in self.worker_states:
            del self.worker_states[worker_id]

    def reset_camera(self, camera_id: str):
        """카메라별 모든 작업자 상태 초기화"""
        self.worker_states.clear()
        logger.info(f"[{camera_id}] All worker repetition states reset")

    def get_worker_status(self, worker_id: int) -> Optional[Dict]:
        """
        작업자 반복동작 상태 조회

        Returns:
            상태 딕셔너리 또는 None
        """
        if worker_id not in self.worker_states:
            return None

        state = self.worker_states[worker_id]

        return {
            "repetition_count": state["repetition_count"],
            "buffer_size": len(state["buffer"]),
            "consecutive_matches": state["consecutive_matches"],
            "best_similarity": state["best_similarity"],
            "pattern_duration": (
                (datetime.now(timezone.utc) - state["pattern_start_time"]).total_seconds()
                if state["pattern_start_time"] else 0.0
            )
        }


# 전역 인스턴스
_repetition_detector_instance: Optional[RepetitionDetector] = None


def get_repetition_detector() -> RepetitionDetector:
    """
    RepetitionDetector 싱글톤 인스턴스 가져오기

    Returns:
        RepetitionDetector 인스턴스
    """
    global _repetition_detector_instance

    if _repetition_detector_instance is None:
        _repetition_detector_instance = RepetitionDetector()
        logger.info("RepetitionDetector initialized (DTW-based)")

    return _repetition_detector_instance
