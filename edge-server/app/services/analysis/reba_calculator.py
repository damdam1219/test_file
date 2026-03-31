"""
REBA (Rapid Entire Body Assessment) Calculator
스켈레톤 좌표로부터 REBA 점수 계산
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class REBACalculator:
    """
    REBA 평가 계산기

    REBA는 전신 작업 자세를 평가하는 도구로,
    목, 몸통, 다리, 팔, 손목 등의 각도를 측정하여 위험도를 산출합니다.

    점수 범위: 1-15
    - 1: 무시 가능 (Negligible)
    - 2-3: 낮음 (Low)
    - 4-7: 중간 (Medium)
    - 8-10: 높음 (High)
    - 11-15: 매우 높음 (Very High)
    """

    # COCO Keypoint 인덱스
    KEYPOINT_INDEX = {
        "nose": 0,
        "left_eye": 1,
        "right_eye": 2,
        "left_ear": 3,
        "right_ear": 4,
        "left_shoulder": 5,
        "right_shoulder": 6,
        "left_elbow": 7,
        "right_elbow": 8,
        "left_wrist": 9,
        "right_wrist": 10,
        "left_hip": 11,
        "right_hip": 12,
        "left_knee": 13,
        "right_knee": 14,
        "left_ankle": 15,
        "right_ankle": 16
    }

    # REBA Score Tables
    TABLE_A = [
        # Trunk 1
        [[1, 2, 3, 4], [2, 3, 4, 5], [2, 4, 5, 6], [3, 5, 6, 7], [4, 6, 7, 8]],
        # Trunk 2
        [[1, 2, 3, 4], [3, 4, 5, 6], [4, 5, 6, 7], [5, 6, 7, 8], [6, 7, 8, 9]],
        # Trunk 3
        [[3, 3, 5, 6], [4, 5, 6, 7], [5, 6, 7, 8], [6, 7, 8, 9], [7, 8, 9, 9]],
        # Trunk 4
        [[5, 5, 6, 7], [6, 6, 7, 8], [7, 7, 8, 9], [8, 8, 9, 9], [8, 8, 9, 9]],
        # Trunk 5
        [[7, 7, 8, 9], [8, 8, 9, 9], [9, 9, 9, 9], [9, 9, 9, 9], [9, 9, 9, 9]]
    ]

    TABLE_B = [
        # Upper Arm 1
        [[1, 2, 2], [1, 2, 3]],
        # Upper Arm 2
        [[1, 2, 3], [2, 3, 4]],
        # Upper Arm 3
        [[3, 4, 5], [4, 5, 5]],
        # Upper Arm 4
        [[4, 5, 5], [5, 6, 7]],
        # Upper Arm 5
        [[6, 7, 8], [7, 8, 8]],
        # Upper Arm 6
        [[7, 8, 8], [8, 9, 9]]
    ]

    TABLE_C = [
        # Score A 1
        [1, 1, 1, 2, 3, 3, 4, 5, 6, 7, 7, 7],
        # Score A 2
        [1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 7, 8],
        # Score A 3
        [2, 3, 3, 3, 4, 5, 6, 7, 7, 8, 8, 8],
        # Score A 4
        [3, 4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9],
        # Score A 5
        [4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9, 9],
        # Score A 6
        [6, 6, 6, 7, 8, 8, 9, 9, 10, 10, 10, 10],
        # Score A 7
        [7, 7, 7, 8, 9, 9, 9, 10, 10, 11, 11, 11],
        # Score A 8
        [8, 8, 8, 9, 10, 10, 10, 10, 10, 11, 11, 11],
        # Score A 9
        [9, 9, 9, 10, 10, 10, 11, 11, 11, 12, 12, 12],
        # Score A 10
        [10, 10, 10, 11, 11, 11, 11, 12, 12, 12, 12, 12],
        # Score A 11
        [11, 11, 11, 11, 12, 12, 12, 12, 12, 12, 12, 12],
        # Score A 12
        [12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12]
    ]

    def __init__(self):
        """초기화"""
        pass

    def calculate_angle(
        self,
        p1: Tuple[float, float],
        p2: Tuple[float, float],
        p3: Tuple[float, float]
    ) -> float:
        """
        세 점으로 이루는 각도 계산 (p2가 중심점)

        Args:
            p1: 첫 번째 점 (x, y)
            p2: 중심 점 (x, y)
            p3: 세 번째 점 (x, y)

        Returns:
            각도 (degree)
        """
        v1 = np.array([p1[0] - p2[0], p1[1] - p2[1]])
        v2 = np.array([p3[0] - p2[0], p3[1] - p2[1]])

        # 벡터 정규화
        v1_norm = np.linalg.norm(v1)
        v2_norm = np.linalg.norm(v2)

        if v1_norm == 0 or v2_norm == 0:
            return 0.0

        # 내적으로 각도 계산
        cos_angle = np.dot(v1, v2) / (v1_norm * v2_norm)
        cos_angle = np.clip(cos_angle, -1.0, 1.0)
        angle = np.arccos(cos_angle)

        return np.degrees(angle)

    def calculate_vertical_angle(
        self,
        p1: Tuple[float, float],
        p2: Tuple[float, float]
    ) -> float:
        """
        수직선으로부터의 각도 계산

        Args:
            p1: 상위 점 (x, y)
            p2: 하위 점 (x, y)

        Returns:
            수직선으로부터의 각도 (degree)
        """
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]

        if dy == 0:
            return 90.0

        angle = np.degrees(np.arctan(abs(dx) / abs(dy)))
        return angle

    def get_keypoint_coords(
        self,
        keypoints: List[Dict],
        name: str
    ) -> Optional[Tuple[float, float]]:
        """
        키포인트 좌표 가져오기

        Args:
            keypoints: 키포인트 리스트
            name: 키포인트 이름

        Returns:
            (x, y) 좌표 또는 None
        """
        for kpt in keypoints:
            if kpt["name"] == name and kpt["confidence"] > 0.3:
                return (kpt["x"], kpt["y"])
        return None

    def score_neck(self, keypoints: List[Dict]) -> Tuple[int, float]:
        """
        목 점수 계산

        REBA Neck Score:
        - 0-20도 굽힘: 1점
        - 20도 초과 굽힘 또는 신전: 2점
        - +1: 비틀림이나 측면 굽힘

        Returns:
            (점수, 각도)
        """
        # 목 각도: 어깨 중심 - 코
        left_shoulder = self.get_keypoint_coords(keypoints, "left_shoulder")
        right_shoulder = self.get_keypoint_coords(keypoints, "right_shoulder")
        nose = self.get_keypoint_coords(keypoints, "nose")

        if not all([left_shoulder, right_shoulder, nose]):
            return 1, 0.0

        # 어깨 중심
        shoulder_center = (
            (left_shoulder[0] + right_shoulder[0]) / 2,
            (left_shoulder[1] + right_shoulder[1]) / 2
        )

        # 수직선으로부터의 각도
        neck_angle = self.calculate_vertical_angle(nose, shoulder_center)

        # 점수 결정
        if neck_angle <= 20:
            score = 1
        else:
            score = 2

        return score, neck_angle

    def score_trunk(self, keypoints: List[Dict]) -> Tuple[int, float]:
        """
        몸통 점수 계산

        REBA Trunk Score:
        - 직립: 1점
        - 0-20도 굽힘: 2점
        - 20-60도 굽힘: 3점
        - 60도 초과 굽힘: 4점
        - +1: 비틀림이나 측면 굽힘

        Returns:
            (점수, 각도)
        """
        # 몸통 각도: 어깨 중심 - 엉덩이 중심
        left_shoulder = self.get_keypoint_coords(keypoints, "left_shoulder")
        right_shoulder = self.get_keypoint_coords(keypoints, "right_shoulder")
        left_hip = self.get_keypoint_coords(keypoints, "left_hip")
        right_hip = self.get_keypoint_coords(keypoints, "right_hip")

        if not all([left_shoulder, right_shoulder, left_hip, right_hip]):
            return 1, 0.0

        shoulder_center = (
            (left_shoulder[0] + right_shoulder[0]) / 2,
            (left_shoulder[1] + right_shoulder[1]) / 2
        )
        hip_center = (
            (left_hip[0] + right_hip[0]) / 2,
            (left_hip[1] + right_hip[1]) / 2
        )

        trunk_angle = self.calculate_vertical_angle(shoulder_center, hip_center)

        # 점수 결정
        if trunk_angle <= 5:
            score = 1
        elif trunk_angle <= 20:
            score = 2
        elif trunk_angle <= 60:
            score = 3
        else:
            score = 4

        return score, trunk_angle

    def score_legs(self, keypoints: List[Dict]) -> Tuple[int, float, float, float]:
        """
        다리 점수 계산 (양쪽 무릎 반영)

        REBA Legs Score:
        - 양발 지지, 걷기, 앉기: 1점
        - 한발 지지: 2점
        - +1: 무릎 굽힘 30-60도
        - +2: 무릎 굽힘 60도 초과

        Returns:
            (점수, 왼쪽 무릎 각도, 오른쪽 무릎 각도, 사용한 각도)
        """
        left_score, left_angle = 1, 0.0
        right_score, right_angle = 1, 0.0

        # 왼쪽 다리
        lh = self.get_keypoint_coords(keypoints, "left_hip")
        lk = self.get_keypoint_coords(keypoints, "left_knee")
        la = self.get_keypoint_coords(keypoints, "left_ankle")
        if all([lh, lk, la]):
            left_angle = self.calculate_angle(lh, lk, la)
            if left_angle < 90:
                left_score = 3
            elif left_angle < 150:
                left_score = 2

        # 오른쪽 다리
        rh = self.get_keypoint_coords(keypoints, "right_hip")
        rk = self.get_keypoint_coords(keypoints, "right_knee")
        ra = self.get_keypoint_coords(keypoints, "right_ankle")
        if all([rh, rk, ra]):
            right_angle = self.calculate_angle(rh, rk, ra)
            if right_angle < 90:
                right_score = 3
            elif right_angle < 150:
                right_score = 2

        # 더 위험한 쪽 점수 사용 (REBA: worst side)
        legs_score = max(left_score, right_score)
        used_angle = left_angle if left_score >= right_score else right_angle
        return legs_score, left_angle, right_angle, used_angle

    def score_upper_arm(self, keypoints: List[Dict], side: str = "left") -> Tuple[int, float]:
        """
        상완 점수 계산

        REBA Upper Arm Score:
        - 20도 신전 ~ 20도 굽힘: 1점
        - 20도 초과 신전 또는 20-45도 굽힘: 2점
        - 45-90도 굽힘: 3점
        - 90도 초과 굽힘: 4점
        - +1: 어깨 올림, 팔 외전, 지지

        Returns:
            (점수, 각도)
        """
        shoulder = self.get_keypoint_coords(keypoints, f"{side}_shoulder")
        elbow = self.get_keypoint_coords(keypoints, f"{side}_elbow")
        hip = self.get_keypoint_coords(keypoints, f"{side}_hip")

        if not all([shoulder, elbow, hip]):
            return 1, 0.0

        # 상완 각도
        upper_arm_angle = self.calculate_angle(hip, shoulder, elbow)

        # 점수 결정
        if 160 <= upper_arm_angle <= 200:  # -20 ~ 20도
            score = 1
        elif (140 <= upper_arm_angle < 160) or (200 < upper_arm_angle <= 225):  # 20-45도
            score = 2
        elif (90 <= upper_arm_angle < 140) or (225 < upper_arm_angle <= 270):  # 45-90도
            score = 3
        else:  # 90도 초과
            score = 4

        return score, upper_arm_angle

    def score_lower_arm(self, keypoints: List[Dict], side: str = "left") -> Tuple[int, float]:
        """
        전완 점수 계산

        REBA Lower Arm Score:
        - 60-100도 굽힘: 1점
        - 60도 미만 또는 100도 초과 굽힘: 2점

        Returns:
            (점수, 각도)
        """
        shoulder = self.get_keypoint_coords(keypoints, f"{side}_shoulder")
        elbow = self.get_keypoint_coords(keypoints, f"{side}_elbow")
        wrist = self.get_keypoint_coords(keypoints, f"{side}_wrist")

        if not all([shoulder, elbow, wrist]):
            return 1, 0.0

        # 전완 각도
        lower_arm_angle = self.calculate_angle(shoulder, elbow, wrist)

        # 점수 결정
        if 60 <= lower_arm_angle <= 100:
            score = 1
        else:
            score = 2

        return score, lower_arm_angle

    def score_wrist(self, keypoints: List[Dict], side: str = "left") -> Tuple[int, float]:
        """
        손목 점수 계산 (2D 휴리스틱)

        REBA Wrist Score:
        - 중립: 1점
        - 15도 초과 굽힘 또는 신전: 2점
        - +1: 비틀림 또는 측면 굽힘

        Returns:
            (점수, 예상 각도)
        """
        shoulder = self.get_keypoint_coords(keypoints, f"{side}_shoulder")
        elbow = self.get_keypoint_coords(keypoints, f"{side}_elbow")
        wrist = self.get_keypoint_coords(keypoints, f"{side}_wrist")

        if not all([shoulder, elbow, wrist]):
            return 1, 0.0

        # 전완(elbow-wrist)과 상완(shoulder-elbow) 사이 각도로 손목 굽힘 추정
        # 전완이 상완과 크게 어긋나면(비정상 각도) 손목 스트레스 가능
        forearm_angle = self._angle_from_horizontal(elbow, wrist)
        upper_arm_angle = self._angle_from_horizontal(shoulder, elbow)
        wrist_deviation = abs(forearm_angle - upper_arm_angle)

        # 15도 이상 차이 → 손목 굽힘/신전 추정
        if wrist_deviation > 15:
            return 2, wrist_deviation
        return 1, wrist_deviation

    def _angle_from_horizontal(self, p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
        """두 점 연결 선이 수평선과 이루는 각도 (degree)"""
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        if dx == 0:
            return 90.0
        return np.degrees(np.arctan2(dy, dx))

    def _lookup_score_b(
        self,
        upper_arm_score: int,
        lower_arm_score: int,
        wrist_score: int,
    ) -> int:
        """Table B 조회로 Score B 계산"""
        try:
            upper_arm_idx = min(max(0, upper_arm_score - 1), 5)
            lower_arm_idx = min(max(0, lower_arm_score - 1), 1)
            wrist_idx = min(max(0, wrist_score - 1), 2)
            return self.TABLE_B[upper_arm_idx][lower_arm_idx][wrist_idx]
        except (IndexError, TypeError):
            return 1

    def calculate_reba(self, keypoints: List[Dict]) -> Dict:
        """
        REBA 점수 계산 (양팔 + 양다리 반영)

        REBA 프로토콜: 좌/우 각각 평가 후 더 위험한 쪽(높은 점수) 사용

        Args:
            keypoints: 키포인트 리스트

        Returns:
            REBA 결과 딕셔너리 (좌우 팔/다리 각도 포함)
        """
        # Group A: Neck, Trunk, Legs
        neck_score, neck_angle = self.score_neck(keypoints)
        trunk_score, trunk_angle = self.score_trunk(keypoints)
        legs_score, legs_angle_l, legs_angle_r, legs_angle = self.score_legs(keypoints)

        # Group B: 좌측/우측 팔 각각 계산
        upper_arm_l, upper_angle_l = self.score_upper_arm(keypoints, "left")
        lower_arm_l, lower_angle_l = self.score_lower_arm(keypoints, "left")
        wrist_l, wrist_angle_l = self.score_wrist(keypoints, "left")

        upper_arm_r, upper_angle_r = self.score_upper_arm(keypoints, "right")
        lower_arm_r, lower_angle_r = self.score_lower_arm(keypoints, "right")
        wrist_r, wrist_angle_r = self.score_wrist(keypoints, "right")

        # Table A 조회 (trunk 0-4, neck 0-4, legs 0-3)
        try:
            trunk_idx = min(max(0, trunk_score - 1), 4)
            neck_idx = min(max(0, neck_score - 1), 4)
            legs_idx = min(max(0, legs_score - 1), 3)
            score_a = self.TABLE_A[trunk_idx][neck_idx][legs_idx]
        except (IndexError, TypeError):
            score_a = 1

        # Table B: 좌/우 각각 조회 후 더 위험한 쪽(높은 점수) 사용
        score_b_left = self._lookup_score_b(upper_arm_l, lower_arm_l, wrist_l)
        score_b_right = self._lookup_score_b(upper_arm_r, lower_arm_r, wrist_r)
        score_b = max(score_b_left, score_b_right)

        # 최종 사용된 팔 (Score B가 더 높은 쪽)
        arm_used = "left" if score_b_left >= score_b_right else "right"
        upper_arm_score = upper_arm_l if arm_used == "left" else upper_arm_r
        lower_arm_score = lower_arm_l if arm_used == "left" else lower_arm_r
        wrist_score = wrist_l if arm_used == "left" else wrist_r

        # Table C 조회 (Final REBA Score)
        try:
            score_a_idx = min(max(0, score_a - 1), 11)
            score_b_idx = min(max(0, score_b - 1), 11)
            reba_score = self.TABLE_C[score_a_idx][score_b_idx]
        except (IndexError, TypeError):
            reba_score = 1

        # 최종 점수 제한 (1-15)
        reba_score = max(1, min(15, reba_score))

        # 위험도 등급 — models/base.py RiskLevelEnum 과 일치
        if reba_score <= 3:
            risk_level = "LOW"
        elif reba_score <= 7:
            risk_level = "MEDIUM"
        elif reba_score <= 10:
            risk_level = "HIGH"
        else:
            risk_level = "VERY_HIGH"

        return {
            "reba_score": reba_score,
            "risk_level": risk_level,
            "neck_score": neck_score,
            "trunk_score": trunk_score,
            "legs_score": legs_score,
            "upper_arm_score": upper_arm_score,
            "lower_arm_score": lower_arm_score,
            "wrist_score": wrist_score,
            "upper_arm_score_left": upper_arm_l,
            "upper_arm_score_right": upper_arm_r,
            "lower_arm_score_left": lower_arm_l,
            "lower_arm_score_right": lower_arm_r,
            "wrist_score_left": wrist_l,
            "wrist_score_right": wrist_r,
            "arm_used": arm_used,
            "score_a": score_a,
            "score_b": score_b,
            "score_b_left": score_b_left,
            "score_b_right": score_b_right,
            "joint_angles": {
                "neck_angle": float(neck_angle),
                "trunk_angle": float(trunk_angle),
                "legs_angle": float(legs_angle),
                "legs_angle_left": float(legs_angle_l),
                "legs_angle_right": float(legs_angle_r),
                "upper_arm_angle": float(upper_angle_l if arm_used == "left" else upper_angle_r),
                "lower_arm_angle": float(lower_angle_l if arm_used == "left" else lower_angle_r),
                "wrist_angle": float(wrist_angle_l if arm_used == "left" else wrist_angle_r),
                "upper_arm_angle_left": float(upper_angle_l),
                "upper_arm_angle_right": float(upper_angle_r),
                "lower_arm_angle_left": float(lower_angle_l),
                "lower_arm_angle_right": float(lower_angle_r),
                "wrist_angle_left": float(wrist_angle_l),
                "wrist_angle_right": float(wrist_angle_r),
            }
        }


# 전역 인스턴스
_calculator_instance: Optional[REBACalculator] = None


def get_calculator() -> REBACalculator:
    """
    REBACalculator 싱글톤 인스턴스 가져오기

    Returns:
        REBACalculator 인스턴스
    """
    global _calculator_instance

    if _calculator_instance is None:
        _calculator_instance = REBACalculator()

    return _calculator_instance
