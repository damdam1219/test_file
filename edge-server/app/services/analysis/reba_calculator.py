import math
import numpy as np
from app.pipeline.frame_context import RebaResult

# ─── REBA 위험 등급 ───────────────────────────────────────────
def _risk_level(score: int) -> str:
    if score <= 2:  return "LOW"
    if score <= 4:  return "MEDIUM"
    if score <= 8:  return "HIGH"
    return "VERY_HIGH"


# ─── 각도 계산 유틸 ──────────────────────────────────────────
def _angle(a, b, c) -> float:
    """세 점 a-b-c 에서 b를 꼭짓점으로 하는 각도 (도)"""
    v1 = np.array([a[0] - b[0], a[1] - b[1]])
    v2 = np.array([c[0] - b[0], c[1] - b[1]])
    cos = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
    return math.degrees(math.acos(np.clip(cos, -1.0, 1.0)))


def _vertical_angle(a, b) -> float:
    """수직선 기준 a→b 의 기울기 각도 (도)"""
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    return math.degrees(math.atan2(abs(dx), abs(dy) + 1e-6))


# ─── 키포인트 인덱스 (COCO 17개) ────────────────────────────
# 0:코 1:왼눈 2:오른눈 3:왼귀 4:오른귀
# 5:왼어깨 6:오른어깨 7:왼팔꿈치 8:오른팔꿈치
# 9:왼손목 10:오른손목 11:왼골반 12:오른골반
# 13:왼무릎 14:오른무릎 15:왼발목 16:오른발목

_MIN_CONF = 0.3  # 키포인트 최소 신뢰도


def _kp(keypoints: list, idx: int) -> tuple[float, float] | None:
    """신뢰도 통과한 키포인트 좌표 반환, 미통과 시 None"""
    if idx >= len(keypoints):
        return None
    x, y, c = keypoints[idx]
    return (x, y) if c >= _MIN_CONF else None


# ─── 각 신체 부위 점수 계산 ──────────────────────────────────

def _neck_score(keypoints: list) -> tuple[int, float]:
    """목 점수 (1~3) + 각도"""
    nose     = _kp(keypoints, 0)
    l_sh     = _kp(keypoints, 5)
    r_sh     = _kp(keypoints, 6)
    if not all([nose, l_sh, r_sh]):
        return 1, 0.0
    mid_sh   = ((l_sh[0] + r_sh[0]) / 2, (l_sh[1] + r_sh[1]) / 2)
    angle    = _vertical_angle(mid_sh, nose)
    if angle <= 20:  return 1, angle
    if angle <= 45:  return 2, angle
    return 3, angle


def _trunk_score(keypoints: list) -> tuple[int, float]:
    """몸통 점수 (1~4) + 각도"""
    l_sh  = _kp(keypoints, 5)
    r_sh  = _kp(keypoints, 6)
    l_hip = _kp(keypoints, 11)
    r_hip = _kp(keypoints, 12)
    if not all([l_sh, r_sh, l_hip, r_hip]):
        return 1, 0.0
    mid_sh  = ((l_sh[0] + r_sh[0]) / 2, (l_sh[1] + r_sh[1]) / 2)
    mid_hip = ((l_hip[0] + r_hip[0]) / 2, (l_hip[1] + r_hip[1]) / 2)
    angle   = _vertical_angle(mid_hip, mid_sh)
    if angle <= 10:  return 1, angle
    if angle <= 20:  return 2, angle
    if angle <= 60:  return 3, angle
    return 4, angle


def _legs_score(keypoints: list) -> tuple[int, float]:
    """다리 점수 (1~2) + 각도"""
    l_hip   = _kp(keypoints, 11)
    r_hip   = _kp(keypoints, 12)
    l_knee  = _kp(keypoints, 13)
    r_knee  = _kp(keypoints, 14)
    l_ankle = _kp(keypoints, 15)
    r_ankle = _kp(keypoints, 16)
    if not all([l_hip, l_knee, l_ankle, r_hip, r_knee, r_ankle]):
        return 1, 0.0
    angle_l = _angle(l_hip, l_knee, l_ankle)
    angle_r = _angle(r_hip, r_knee, r_ankle)
    avg     = (angle_l + angle_r) / 2
    knee_flex = 180 - avg
    return (1 if knee_flex <= 30 else 2), knee_flex


def _upper_arm_score(keypoints: list, side: str = "left") -> tuple[int, float]:
    """상완 점수 (1~4) + 각도"""
    sh_idx = 5 if side == "left" else 6
    el_idx = 7 if side == "left" else 8
    sh  = _kp(keypoints, sh_idx)
    el  = _kp(keypoints, el_idx)
    hip = _kp(keypoints, 11 if side == "left" else 12)
    if not all([sh, el, hip]):
        return 1, 0.0
    angle = _angle(hip, sh, el)
    flex  = 180 - angle
    if flex <= 20:  return 1, flex
    if flex <= 45:  return 2, flex
    if flex <= 90:  return 3, flex
    return 4, flex


def _lower_arm_score(keypoints: list, side: str = "left") -> tuple[int, float]:
    """전완 점수 (1~2) + 각도"""
    sh_idx = 5 if side == "left" else 6
    el_idx = 7 if side == "left" else 8
    wr_idx = 9 if side == "left" else 10
    sh = _kp(keypoints, sh_idx)
    el = _kp(keypoints, el_idx)
    wr = _kp(keypoints, wr_idx)
    if not all([sh, el, wr]):
        return 1, 0.0
    angle = _angle(sh, el, wr)
    if 60 <= angle <= 100:  return 1, angle
    return 2, angle


def _wrist_score(keypoints: list, side: str = "left") -> tuple[int, float]:
    """손목 점수 (1~2) — 전완-손목 각도로 추정"""
    el_idx = 7 if side == "left" else 8
    wr_idx = 9 if side == "left" else 10
    el = _kp(keypoints, el_idx)
    wr = _kp(keypoints, wr_idx)
    if not all([el, wr]):
        return 1, 0.0
    angle = _vertical_angle(el, wr)
    return (1 if angle <= 15 else 2), angle


# ─── REBA 테이블 A (목+몸통+다리) ────────────────────────────
_TABLE_A = [
    # legs=1        legs=2
    [[1,2],[2,3],[2,3],[3,4]],   # trunk=1
    [[2,3],[3,4],[3,4],[4,5]],   # trunk=2
    [[3,4],[4,5],[4,5],[5,6]],   # trunk=3
    [[4,5],[5,6],[6,7],[6,8]],   # trunk=4
]
# 인덱스: TABLE_A[trunk-1][neck-1][legs-1]

# ─── REBA 테이블 B (상완+전완+손목) ──────────────────────────
_TABLE_B = [
    # lower_arm=1   lower_arm=2
    [[1,2],[2,3],[2,3]],   # upper_arm=1
    [[1,2],[2,3],[3,4]],   # upper_arm=2
    [[3,4],[4,5],[5,5]],   # upper_arm=3
    [[4,5],[5,6],[6,7]],   # upper_arm=4
]
# 인덱스: TABLE_B[upper_arm-1][lower_arm-1][wrist-1]

# ─── REBA 테이블 C (A+B → 최종 점수) ────────────────────────
_TABLE_C = [
    [1,1,2,3,4,6,7,8,9,10,11,12],
    [1,2,3,4,4,6,7,8,9,10,11,12],
    [2,3,3,4,5,7,8,9,10,11,11,12],
    [3,4,4,5,6,8,9,10,11,11,12,12],
    [4,4,4,5,6,8,9,10,11,12,12,12],
    [6,6,6,7,8,10,11,12,12,12,12,12],
    [7,7,7,8,9,10,11,12,12,12,12,12],
    [8,8,8,9,10,11,12,12,12,12,12,12],
    [9,9,9,10,11,12,12,12,12,12,12,12],
    [10,10,10,11,12,12,12,12,12,12,12,12],
    [11,11,11,12,12,12,12,12,12,12,12,12],
    [12,12,12,12,12,12,12,12,12,12,12,12],
]


def calculate_reba(keypoints: list[list[float]]) -> RebaResult | None:
    """
    키포인트 17개로 REBA 점수 계산.
    핵심 키포인트 부족 시 None 반환.
    """
    # 핵심 키포인트 최소 확인 (어깨, 골반)
    required = [5, 6, 11, 12]
    for idx in required:
        if _kp(keypoints, idx) is None:
            return None

    neck_s,      neck_a      = _neck_score(keypoints)
    trunk_s,     trunk_a     = _trunk_score(keypoints)
    legs_s,      legs_a      = _legs_score(keypoints)
    upper_arm_s, upper_arm_a = _upper_arm_score(keypoints)
    lower_arm_s, lower_arm_a = _lower_arm_score(keypoints)
    wrist_s,     wrist_a     = _wrist_score(keypoints)

    # 테이블 A: 목(1~3) × 몸통(1~4) × 다리(1~2)
    neck_idx  = min(neck_s, 3) - 1
    trunk_idx = min(trunk_s, 4) - 1
    legs_idx  = min(legs_s, 2) - 1
    score_a   = _TABLE_A[trunk_idx][neck_idx][legs_idx]

    # 테이블 B: 상완(1~4) × 전완(1~2) × 손목(1~2)
    ua_idx = min(upper_arm_s, 4) - 1
    la_idx = min(lower_arm_s, 2) - 1
    wr_idx = min(wrist_s, 2) - 1
    score_b = _TABLE_B[ua_idx][la_idx][wr_idx]

    # 테이블 C → 최종 REBA 점수
    c_row = min(score_a, 12) - 1
    c_col = min(score_b, 12) - 1
    reba_score = _TABLE_C[c_row][c_col]

    return RebaResult(
        score        = reba_score,
        risk_level   = _risk_level(reba_score),
        neck_score   = neck_s,
        trunk_score  = trunk_s,
        legs_score   = legs_s,
        upper_arm_score = upper_arm_s,
        lower_arm_score = lower_arm_s,
        wrist_score  = wrist_s,
        score_a      = score_a,
        score_b      = score_b,
        joint_angles = {
            "neck":      round(neck_a, 1),
            "trunk":     round(trunk_a, 1),
            "legs":      round(legs_a, 1),
            "upper_arm": round(upper_arm_a, 1),
            "lower_arm": round(lower_arm_a, 1),
            "wrist":     round(wrist_a, 1),
        },
    )
