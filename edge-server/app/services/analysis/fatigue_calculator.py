"""
피로도 계산 모델 V2 (Exponential Fatigue Model)
REBA 점수 기반 지수적 누적 및 감쇠 모델
"""

import numpy as np
from collections import deque
from typing import Dict, List, Optional
from datetime import datetime, timezone
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class BodyPart(str, Enum):
    """신체 부위"""
    NECK = "neck"
    TRUNK = "trunk"
    LEGS = "legs"
    UPPER_ARM = "upper_arm"
    LOWER_ARM = "lower_arm"
    WRIST = "wrist"


class BodyPartFatigue:
    """부위별 피로도 상태"""

    def __init__(self, part: BodyPart):
        self.part = part
        self.fatigue: float = 0.0  # 현재 피로도 (0~100)
        self.peak_fatigue: float = 0.0  # 최대 도달 피로도
        self.last_score: int = 0  # 마지막 REBA 점수
        self.last_update: datetime = datetime.now(timezone.utc)
        self.sustained_time: float = 0.0  # 위험 자세 유지 시간 (초)
        self.last_fatigue: float = 0.0  # 이전 피로도 (임계값 복귀 감지용)
        self.alert_sent: bool = False  # 주의 알림 전송 여부
        self.danger_sent: bool = False  # 위험 알림 전송 여부


class WorkerFatigue:
    """작업자 단위 피로도"""

    def __init__(self, worker_id: int):
        self.worker_id = worker_id
        self.body_parts: Dict[BodyPart, BodyPartFatigue] = {
            part: BodyPartFatigue(part) for part in BodyPart
        }
        self.overall_fatigue: float = 0.0
        self.last_overall_fatigue: float = 0.0  # 이전 종합 피로도
        self.overall_warning_sent: bool = False  # 종합 주의 알림 전송 여부
        self.overall_danger_sent: bool = False  # 종합 위험 알림 전송 여부
        self.total_work_time: float = 0.0  # 총 작업 시간 (초)
        # maxlen=100으로 무한 증가 방지, 쿨다운 체크는 최근 항목만 보면 충분
        self.alerts: deque = deque(maxlen=100)
        self.pending_alerts: List[Dict] = []  # 프론트로 전송할 알림


class FatigueCalculatorV2:
    """
    피로도 누적 계산기 V2

    핵심 개념:
    1. 위험 자세 유지 시 → 지수적 누적 (포화 모델)
    2. 안전 자세 복귀 시 → 지수적 감쇠 (자연스러운 회복)
    3. 부위별 독립 계산
    """

    # ===== 모델 파라미터 =====

    # 피로 누적
    ACCUMULATION_RATE = 1.0  # 2.5 → 1.0 (더 현실적인 누적 속도)
    MAX_FATIGUE = 100.0

    # 피로 감쇠
    DECAY_RATE = 0.06  # 0.03 → 0.06 (더 빠른 회복)

    # 알림 기준 — config.py 에서 가져옴
    from app.config import settings as _s
    WARNING_THRESHOLD = _s.FATIGUE_WARNING_PCT
    DANGER_THRESHOLD  = _s.FATIGUE_DANGER_PCT
    ALERT_COOLDOWN    = _s.FATIGUE_ALERT_COOLDOWN_SEC

    # 부위별 설정
    RISK_START_SCORES = {
        BodyPart.NECK: 2,        # 목은 민감
        BodyPart.TRUNK: 3,       # 몸통은 조금 여유
        BodyPart.LEGS: 2,
        BodyPart.UPPER_ARM: 2,
        BodyPart.LOWER_ARM: 2,
        BodyPart.WRIST: 2
    }

    PART_WEIGHTS = {
        BodyPart.TRUNK: 1.5,
        BodyPart.NECK: 1.3,
        BodyPart.LEGS: 1.0,
        BodyPart.UPPER_ARM: 1.0,
        BodyPart.LOWER_ARM: 1.0,
        BodyPart.WRIST: 1.0
    }

    MAX_PART_SCORES = {
        BodyPart.NECK: 3,
        BodyPart.TRUNK: 5,
        BodyPart.LEGS: 4,
        BodyPart.UPPER_ARM: 6,
        BodyPart.LOWER_ARM: 2,
        BodyPart.WRIST: 3
    }

    def __init__(self):
        """초기화"""
        # 작업자별 피로도 상태
        self.worker_states: Dict[int, WorkerFatigue] = {}

    def _calculate_fatigue_accumulation(
        self,
        score: int,
        current_fatigue: float,
        dt: float,
        part: BodyPart
    ) -> float:
        """
        피로도 누적 계산 (지수 포화 모델)

        Args:
            score: REBA 부위별 점수
            current_fatigue: 현재 피로도
            dt: 경과 시간 (초)
            part: 신체 부위

        Returns:
            누적된 피로도 증가량
        """
        risk_start = self.RISK_START_SCORES.get(part, 2)
        max_score = self.MAX_PART_SCORES.get(part, 5)
        weight = self.PART_WEIGHTS.get(part, 1.0)

        # REBA 점수가 위험 기준 미만이면 누적 없음
        if score < risk_start:
            return 0.0

        # 정규화된 점수 (0~1 범위)
        normalized_score = (score - risk_start + 1) / max_score

        # 포화 모델: 피로도가 높아질수록 누적 속도 감소
        saturation_factor = 1.0 - (current_fatigue / self.MAX_FATIGUE)

        # 피로도 증가량
        accumulation = (
            normalized_score
            * self.ACCUMULATION_RATE
            * weight
            * dt
            * saturation_factor
        )

        return accumulation

    def _calculate_fatigue_decay(
        self,
        current_fatigue: float,
        dt: float
    ) -> float:
        """
        피로도 감쇠 계산 (지수 감쇠)

        Args:
            current_fatigue: 현재 피로도
            dt: 경과 시간 (초)

        Returns:
            감쇠 후 피로도
        """
        # 지수 감쇠: fatigue = fatigue × exp(-decay_rate × dt)
        decayed_fatigue = current_fatigue * np.exp(-self.DECAY_RATE * dt)

        return decayed_fatigue

    def _check_alerts(
        self,
        worker_state: WorkerFatigue,
        part_fatigue: BodyPartFatigue,
        timestamp: datetime
    ):
        """
        부위별 피로도 알림 체크 및 생성

        Args:
            worker_state: 작업자 상태
            part_fatigue: 부위별 피로도
            timestamp: 현재 시간
        """
        fatigue_level = part_fatigue.fatigue

        # 위험 알림 (80% 이상)
        if fatigue_level >= self.DANGER_THRESHOLD and not part_fatigue.danger_sent:
            alert = {
                "track_id": worker_state.worker_id,
                "level": "danger",
                "type": "fatigue",
                "body_part": part_fatigue.part.value,
                "fatigue": fatigue_level,
                "timestamp": timestamp,
                "message": f"작업자 #{worker_state.worker_id} {self._get_korean_name(part_fatigue.part)} 피로도 위험 ({fatigue_level:.1f}%)"
            }
            worker_state.alerts.append(alert)
            worker_state.pending_alerts.append(alert)
            part_fatigue.danger_sent = True
            logger.error(f"Worker {worker_state.worker_id}: {alert['message']}")

        # 주의 알림 (60% 이상)
        elif fatigue_level >= self.WARNING_THRESHOLD and not part_fatigue.alert_sent:
            alert = {
                "track_id": worker_state.worker_id,
                "level": "warning",
                "type": "fatigue",
                "body_part": part_fatigue.part.value,
                "fatigue": fatigue_level,
                "timestamp": timestamp,
                "message": f"작업자 #{worker_state.worker_id} {self._get_korean_name(part_fatigue.part)} 피로도 주의 ({fatigue_level:.1f}%)"
            }
            worker_state.alerts.append(alert)
            worker_state.pending_alerts.append(alert)
            part_fatigue.alert_sent = True
            logger.warning(f"Worker {worker_state.worker_id}: {alert['message']}")

        # 피로도가 임계값 아래로 떨어지면 플래그 리셋 (재발생 가능하도록)
        if fatigue_level < self.WARNING_THRESHOLD and part_fatigue.last_fatigue >= self.WARNING_THRESHOLD:
            part_fatigue.alert_sent = False
            part_fatigue.danger_sent = False
            logger.info(f"Worker {worker_state.worker_id} {part_fatigue.part.value}: 피로도 정상 복귀, 알림 플래그 리셋")
        elif fatigue_level < self.DANGER_THRESHOLD and part_fatigue.last_fatigue >= self.DANGER_THRESHOLD:
            part_fatigue.danger_sent = False
            logger.info(f"Worker {worker_state.worker_id} {part_fatigue.part.value}: 위험→주의 복귀, 위험 알림 플래그 리셋")
        
        part_fatigue.last_fatigue = fatigue_level

    def _check_overall_alerts(
        self,
        worker_state: WorkerFatigue,
        timestamp: datetime
    ):
        """
        종합 피로도 알림 체크

        Args:
            worker_state: 작업자 상태
            timestamp: 현재 시간
        """
        overall = worker_state.overall_fatigue

        # 위험 알림 (80% 이상)
        if overall >= self.DANGER_THRESHOLD and not worker_state.overall_danger_sent:
            alert = {
                "track_id": worker_state.worker_id,
                "level": "danger",
                "type": "fatigue",
                "body_part": "overall",
                "fatigue": overall,
                "timestamp": timestamp,
                "message": f"작업자 #{worker_state.worker_id} 종합 피로도 위험 ({overall:.1f}%)"
            }
            worker_state.alerts.append(alert)
            worker_state.pending_alerts.append(alert)
            worker_state.overall_danger_sent = True
            logger.error(f"Worker {worker_state.worker_id}: {alert['message']}")

        # 주의 알림 (60% 이상)
        elif overall >= self.WARNING_THRESHOLD and not worker_state.overall_warning_sent:
            alert = {
                "track_id": worker_state.worker_id,
                "level": "warning",
                "type": "fatigue",
                "body_part": "overall",
                "fatigue": overall,
                "timestamp": timestamp,
                "message": f"작업자 #{worker_state.worker_id} 종합 피로도 주의 ({overall:.1f}%)"
            }
            worker_state.alerts.append(alert)
            worker_state.pending_alerts.append(alert)
            worker_state.overall_warning_sent = True
            logger.warning(f"Worker {worker_state.worker_id}: {alert['message']}")

        # 종합 피로도 복귀 시 플래그 리셋
        if overall < self.WARNING_THRESHOLD and worker_state.last_overall_fatigue >= self.WARNING_THRESHOLD:
            worker_state.overall_warning_sent = False
            worker_state.overall_danger_sent = False
            logger.info(f"Worker {worker_state.worker_id}: 종합 피로도 정상 복귀, 알림 플래그 리셋")
        elif overall < self.DANGER_THRESHOLD and worker_state.last_overall_fatigue >= self.DANGER_THRESHOLD:
            worker_state.overall_danger_sent = False
            logger.info(f"Worker {worker_state.worker_id}: 종합 피로도 위험→주의 복귀, 위험 알림 플래그 리셋")

        worker_state.last_overall_fatigue = overall

    def update_worker_fatigue(
        self,
        worker_id: int,
        reba_result: Dict,
        timestamp: datetime
    ) -> Dict:
        """
        작업자 피로도 업데이트 (프레임 단위)

        Args:
            worker_id: 작업자 ID
            reba_result: REBA 계산 결과
            timestamp: 현재 시간

        Returns:
            업데이트된 피로도 정보
        """
        # 작업자 상태 초기화
        if worker_id not in self.worker_states:
            self.worker_states[worker_id] = WorkerFatigue(worker_id)

        state = self.worker_states[worker_id]

        # 부위별 REBA 점수 매핑
        part_scores = {
            BodyPart.NECK: reba_result.get("neck_score", 1),
            BodyPart.TRUNK: reba_result.get("trunk_score", 1),
            BodyPart.LEGS: reba_result.get("legs_score", 1),
            BodyPart.UPPER_ARM: reba_result.get("upper_arm_score", 1),
            BodyPart.LOWER_ARM: reba_result.get("lower_arm_score", 1),
            BodyPart.WRIST: reba_result.get("wrist_score", 1)
        }

        # 부위별 피로도 업데이트
        for part, score in part_scores.items():
            part_fatigue = state.body_parts[part]

            # 경과 시간 계산 (초 단위)
            dt = (timestamp - part_fatigue.last_update).total_seconds()

            # 프레임 드랍 방지: 너무 긴 간격은 제한 (최대 5초)
            dt = min(dt, 5.0)

            risk_start = self.RISK_START_SCORES.get(part, 2)

            if score >= risk_start:
                # 위험 자세 → 피로도 누적
                accumulation = self._calculate_fatigue_accumulation(
                    score,
                    part_fatigue.fatigue,
                    dt,
                    part
                )
                part_fatigue.fatigue = min(
                    self.MAX_FATIGUE,
                    part_fatigue.fatigue + accumulation
                )
                part_fatigue.sustained_time += dt
            else:
                # 안전 자세 → 피로도 감쇠
                part_fatigue.fatigue = self._calculate_fatigue_decay(
                    part_fatigue.fatigue,
                    dt
                )
                part_fatigue.sustained_time = 0.0  # 리셋

            # 최대 피로도 기록
            if part_fatigue.fatigue > part_fatigue.peak_fatigue:
                part_fatigue.peak_fatigue = part_fatigue.fatigue

            # 상태 업데이트
            part_fatigue.last_score = score
            part_fatigue.last_update = timestamp

            # 알림 체크
            self._check_alerts(state, part_fatigue, timestamp)

        # 종합 피로도 계산 (가중 평균)
        total_weighted_fatigue = 0.0
        total_weight = 0.0

        for part, part_fatigue in state.body_parts.items():
            weight = self.PART_WEIGHTS.get(part, 1.0)
            total_weighted_fatigue += part_fatigue.fatigue * weight
            total_weight += weight

        state.overall_fatigue = total_weighted_fatigue / total_weight if total_weight > 0 else 0.0

        # 종합 피로도 알림 체크
        self._check_overall_alerts(state, timestamp)

        # 총 작업 시간 업데이트
        state.total_work_time += dt

        # 프론트엔드 전송용 데이터 구성
        result = {
            "overall_fatigue": round(state.overall_fatigue, 1),
            "body_parts": {
                part.value: {
                    "name": self._get_korean_name(part),
                    "fatigue": round(pf.fatigue, 1),
                    "peak": round(pf.peak_fatigue, 1),
                    "sustained_time": round(pf.sustained_time, 1)
                }
                for part, pf in state.body_parts.items()
            }
        }

        # 대기 중인 알림이 있으면 포함
        if state.pending_alerts:
            result["alerts"] = state.pending_alerts
            state.pending_alerts = []  # 전송 후 클리어

        return result

    def get_worker_alerts(self, worker_id: int, last_n: int = 5) -> List[Dict]:
        """
        작업자 최근 알림 조회

        Args:
            worker_id: 작업자 ID
            last_n: 최근 N개

        Returns:
            알림 리스트
        """
        if worker_id not in self.worker_states:
            return []

        return list(self.worker_states[worker_id].alerts)[-last_n:]

    def reset_worker_fatigue(self, worker_id: int):
        """작업자 피로도 초기화"""
        if worker_id in self.worker_states:
            del self.worker_states[worker_id]

    def _get_korean_name(self, part: BodyPart) -> str:
        """신체 부위 한글 이름"""
        names = {
            BodyPart.NECK: "목",
            BodyPart.TRUNK: "몸통",
            BodyPart.LEGS: "다리",
            BodyPart.UPPER_ARM: "상완",
            BodyPart.LOWER_ARM: "전완",
            BodyPart.WRIST: "손목"
        }
        return names.get(part, part.value)


# 전역 인스턴스
_fatigue_calculator_v2_instance: Optional[FatigueCalculatorV2] = None


def get_fatigue_calculator_v2() -> FatigueCalculatorV2:
    """
    FatigueCalculatorV2 싱글톤 인스턴스 가져오기

    Returns:
        FatigueCalculatorV2 인스턴스
    """
    global _fatigue_calculator_v2_instance

    if _fatigue_calculator_v2_instance is None:
        _fatigue_calculator_v2_instance = FatigueCalculatorV2()
        logger.info("FatigueCalculatorV2 (Exponential Model) initialized")

    return _fatigue_calculator_v2_instance
