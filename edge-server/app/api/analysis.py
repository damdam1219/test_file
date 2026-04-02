import base64
import os
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import Response
from sqlalchemy import select, func, and_, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.fatigue_log import FatigueLog
from app.models.alert import Alert
from app.models.reba import RebaResult
from app.models.camera import Camera
from app.models.base import AlertLevelEnum, AlertTypeEnum

router = APIRouter(prefix="/analysis", tags=["analysis"])


def _date_range(start: str, end: str):
    """날짜 문자열(YYYY-MM-DD)을 datetime 범위로 변환"""
    s = datetime.strptime(start, "%Y-%m-%d")
    e = datetime.strptime(end, "%Y-%m-%d") + timedelta(days=1)
    return s, e


# ─── 1. 통계 요약 카드 ────────────────────────────────────────
@router.get("/summary")
async def get_summary(
    start: str = Query(default=None),
    end:   str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    today = date.today().isoformat()
    s, e = _date_range(start or today, end or today)

    # 알림 건수
    alert_count = await db.scalar(
        select(func.count(Alert.id)).where(
            and_(Alert.timestamp >= s, Alert.timestamp < e)
        )
    ) or 0

    # 위험(danger) 알림 건수
    danger_count = await db.scalar(
        select(func.count(Alert.id)).where(
            and_(
                Alert.timestamp >= s, Alert.timestamp < e,
                Alert.alert_level == AlertLevelEnum.DANGER,
            )
        )
    ) or 0

    # 평균 피로도
    avg_fatigue = await db.scalar(
        select(func.avg(FatigueLog.fatigue_pct)).where(
            and_(FatigueLog.logged_at >= s, FatigueLog.logged_at < e)
        )
    )

    # 평균 REBA
    avg_reba = await db.scalar(
        select(func.avg(RebaResult.reba_score)).where(
            and_(RebaResult.timestamp >= s, RebaResult.timestamp < e)
        )
    )

    return {
        "danger_count": danger_count,
        "alert_count":  alert_count,
        "avg_fatigue":  round(float(avg_fatigue), 1) if avg_fatigue else 0.0,
        "avg_reba":     round(float(avg_reba), 1)    if avg_reba    else 0.0,
    }


# ─── 2. 시간대별 피로도 추이 ─────────────────────────────────
@router.get("/fatigue-trend")
async def get_fatigue_trend(
    start: str = Query(default=None),
    end:   str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    today = date.today().isoformat()
    s, e = _date_range(start or today, end or today)

    rows = await db.execute(
        select(
            func.date_trunc("hour", FatigueLog.logged_at).label("hour"),
            func.avg(FatigueLog.fatigue_pct).label("fatigue"),
        )
        .where(and_(FatigueLog.logged_at >= s, FatigueLog.logged_at < e))
        .group_by("hour")
        .order_by("hour")
    )
    result = rows.all()

    return [
        {
            "time":    row.hour.strftime("%H:%M"),
            "fatigue": round(float(row.fatigue), 1),
        }
        for row in result
    ]


# ─── 3. 알림 목록 ────────────────────────────────────────────
@router.get("/alerts")
async def get_alerts(
    start:  str = Query(default=None),
    end:    str = Query(default=None),
    limit:  int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
):
    today = date.today().isoformat()
    s, e = _date_range(start or today, end or today)

    rows = await db.execute(
        select(Alert, Camera.name.label("camera_name"), Camera.zone.label("camera_zone"))
        .join(Camera, Camera.id == Alert.camera_id, isouter=True)
        .where(and_(Alert.timestamp >= s, Alert.timestamp < e))
        .order_by(Alert.timestamp.desc())
        .limit(limit)
    )
    rows = rows.all()

    result = []
    for row in rows:
        a = row.Alert
        result.append({
            "id":            a.id,
            "type":          "danger" if a.alert_level == AlertLevelEnum.DANGER else "warning",
            "alert_type":    a.alert_type.value,
            "message":       a.message,
            "timestamp":     a.timestamp.isoformat(),
            "camera_id":     a.camera_id,
            "camera_name":   row.camera_name or "",
            "camera_zone":   row.camera_zone or "",
            "track_id":      a.track_id,
            "has_snapshot":  a.snapshot_path is not None and os.path.exists(a.snapshot_path),
        })
    return result


# ─── 알림 스냅샷 이미지 ──────────────────────────────────────
@router.get("/alerts/{alert_id}/snapshot")
async def get_alert_snapshot(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
):
    row = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = row.scalar_one_or_none()
    if not alert or not alert.snapshot_path:
        raise HTTPException(status_code=404, detail="스냅샷 없음")
    if not os.path.exists(alert.snapshot_path):
        raise HTTPException(status_code=404, detail="스냅샷 파일 없음")
    with open(alert.snapshot_path, "rb") as f:
        img_bytes = f.read()
    b64 = base64.b64encode(img_bytes).decode("utf-8")
    return {"snapshot": b64}


# ─── 4. 작업자 랭킹 ──────────────────────────────────────────
@router.get("/worker-ranking")
async def get_worker_ranking(
    start: str = Query(default=None),
    end:   str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    today = date.today().isoformat()
    s, e = _date_range(start or today, end or today)

    rows = await db.execute(
        select(
            FatigueLog.track_id,
            func.avg(FatigueLog.fatigue_pct).label("avg_fatigue"),
            func.avg(FatigueLog.avg_reba).label("avg_reba"),
            func.count(FatigueLog.id).label("log_count"),
            # 가장 피로도 높은 부위 (최빈값 근사: avg로 가장 높은 컬럼)
            func.avg(FatigueLog.neck_fatigue).label("neck"),
            func.avg(FatigueLog.trunk_fatigue).label("trunk"),
            func.avg(FatigueLog.legs_fatigue).label("legs"),
            func.avg(FatigueLog.upper_arm_fatigue).label("upper_arms"),
            func.avg(FatigueLog.lower_arm_fatigue).label("lower_arms"),
            func.avg(FatigueLog.wrist_fatigue).label("wrist"),
        )
        .where(and_(FatigueLog.logged_at >= s, FatigueLog.logged_at < e))
        .group_by(FatigueLog.track_id)
        .order_by(func.avg(FatigueLog.avg_reba).desc())
        .limit(10)
    )
    rows = rows.all()

    JOINT_LABELS = {
        "neck": "목", "trunk": "허리/몸통", "legs": "다리",
        "upper_arms": "어깨/상완", "lower_arms": "팔꿈치/하완", "wrist": "손목",
    }

    result = []
    for i, row in enumerate(rows):
        joints = {
            "neck": float(row.neck), "trunk": float(row.trunk),
            "legs": float(row.legs), "upper_arms": float(row.upper_arms),
            "lower_arms": float(row.lower_arms), "wrist": float(row.wrist),
        }
        weak_key = max(joints, key=joints.get)
        result.append({
            "rank":          i + 1,
            "worker_id":     row.track_id,
            "avg_fatigue":   round(float(row.avg_fatigue), 1),
            "avg_reba":      round(float(row.avg_reba), 1),
            "danger_count":  row.log_count,
            "weak_joint":    JOINT_LABELS[weak_key],
            "weak_joint_key": weak_key,
        })
    return result


# ─── 5. 관절별 부하 ──────────────────────────────────────────
@router.get("/joint-usage")
async def get_joint_usage(
    start: str = Query(default=None),
    end:   str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    today = date.today().isoformat()
    s, e = _date_range(start or today, end or today)

    row = await db.execute(
        select(
            func.avg(FatigueLog.neck_fatigue).label("neck"),
            func.avg(FatigueLog.trunk_fatigue).label("trunk"),
            func.avg(FatigueLog.legs_fatigue).label("legs"),
            func.avg(FatigueLog.upper_arm_fatigue).label("upper_arms"),
            func.avg(FatigueLog.lower_arm_fatigue).label("lower_arms"),
            func.avg(FatigueLog.wrist_fatigue).label("wrist"),
        )
        .where(and_(FatigueLog.logged_at >= s, FatigueLog.logged_at < e))
    )
    r = row.one_or_none()
    if r is None:
        return []

    joints = [
        {"joint": "neck",       "label": "목",          "avg_fatigue": round(float(r.neck or 0), 1),       "usage_ratio": round(float(r.neck or 0), 1)},
        {"joint": "trunk",      "label": "허리/몸통",    "avg_fatigue": round(float(r.trunk or 0), 1),      "usage_ratio": round(float(r.trunk or 0), 1)},
        {"joint": "legs",       "label": "다리",         "avg_fatigue": round(float(r.legs or 0), 1),       "usage_ratio": round(float(r.legs or 0), 1)},
        {"joint": "upper_arms", "label": "어깨/상완",    "avg_fatigue": round(float(r.upper_arms or 0), 1), "usage_ratio": round(float(r.upper_arms or 0), 1)},
        {"joint": "lower_arms", "label": "팔꿈치/하완",  "avg_fatigue": round(float(r.lower_arms or 0), 1), "usage_ratio": round(float(r.lower_arms or 0), 1)},
        {"joint": "wrist",      "label": "손목",         "avg_fatigue": round(float(r.wrist or 0), 1),      "usage_ratio": round(float(r.wrist or 0), 1)},
    ]
    return joints


# ─── 6. 구역별 위험 행동 분포 ─────────────────────────────────
@router.get("/danger-distribution")
async def get_danger_distribution(
    start: str = Query(default=None),
    end:   str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """
    zone별 + alert_type별 알림 건수 집계.
    반환 형식: { "전체": [{type, label, count, color}], "구역A": [...], ... }
    """
    today = date.today().isoformat()
    s, e = _date_range(start or today, end or today)

    rows = await db.execute(
        select(
            Camera.zone.label("zone"),
            Alert.alert_type.label("alert_type"),
            func.count(Alert.id).label("cnt"),
        )
        .join(Camera, Camera.id == Alert.camera_id, isouter=True)
        .where(and_(Alert.timestamp >= s, Alert.timestamp < e))
        .group_by(Camera.zone, Alert.alert_type)
        .order_by(Camera.zone, Alert.alert_type)
    )
    rows = rows.all()

    # alert_type → 한국어 레이블 + 색상
    TYPE_META = {
        AlertTypeEnum.REBA:       {"label": "위험자세(REBA)", "color": "#D96B78"},
        AlertTypeEnum.FATIGUE:    {"label": "피로도 초과",    "color": "#D4885A"},
        AlertTypeEnum.REPETITION: {"label": "반복동작",       "color": "#8CABD4"},
        AlertTypeEnum.DANGER:     {"label": "위험행동",       "color": "#C74B5A"},
    }

    # zone → {alert_type: count} 집계
    zone_map: dict[str, dict[str, int]] = {}
    total_map: dict[str, int] = {}

    for row in rows:
        zone = row.zone or "미분류"
        atype = row.alert_type
        cnt = row.cnt

        if zone not in zone_map:
            zone_map[zone] = {}
        zone_map[zone][atype] = zone_map[zone].get(atype, 0) + cnt
        total_map[atype] = total_map.get(atype, 0) + cnt

    def _build_items(count_map: dict) -> list:
        result = []
        for atype, meta in TYPE_META.items():
            cnt = count_map.get(atype, 0)
            if cnt > 0:
                result.append({"type": meta["label"], "count": cnt, "color": meta["color"]})
        return result

    distribution: dict[str, list] = {"전체": _build_items(total_map)}
    for zone, count_map in sorted(zone_map.items()):
        items = _build_items(count_map)
        if items:
            distribution[zone] = items

    return distribution


# ─── 7. 위험 자세 패턴 TOP 5 ──────────────────────────────────
@router.get("/posture-patterns")
async def get_posture_patterns(
    start: str = Query(default=None),
    end:   str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """
    FatigueLog의 부위별 피로도를 기반으로 고위험(>50%) 관절 조합 빈도 TOP 5 반환.
    """
    today = date.today().isoformat()
    s, e = _date_range(start or today, end or today)

    THRESHOLD = 50.0  # 고위험 기준 피로도 %

    JOINTS = [
        ("neck_fatigue",      "neck",       "목"),
        ("trunk_fatigue",     "trunk",      "허리/몸통"),
        ("legs_fatigue",      "legs",       "다리"),
        ("upper_arm_fatigue", "upper_arms", "어깨/상완"),
        ("lower_arm_fatigue", "lower_arms", "팔꿈치/하완"),
        ("wrist_fatigue",     "wrist",      "손목"),
    ]

    # 각 행마다 고위험 관절 조합 문자열 생성 → 집계
    # PostgreSQL: string_agg + CASE 조합으로 집계
    # 각 관절 컬럼에 대해 CASE WHEN > THRESHOLD THEN key ELSE NULL
    joint_cols = [
        func.coalesce(
            case((getattr(FatigueLog, col) > THRESHOLD, key), else_=None),
            None
        ).label(key)
        for col, key, _ in JOINTS
    ]

    rows = await db.execute(
        select(
            *joint_cols,
            func.avg(FatigueLog.avg_reba).label("avg_reba"),
        )
        .where(and_(FatigueLog.logged_at >= s, FatigueLog.logged_at < e))
    )
    all_rows = rows.all()

    KEY_TO_LABEL = {key: label for _, key, label in JOINTS}

    # 조합 빈도 집계 (Python에서 처리)
    from collections import Counter
    pattern_counter: Counter = Counter()
    pattern_reba: dict[tuple, list] = {}

    for row in all_rows:
        active = tuple(sorted(
            key for _, key, _ in JOINTS
            if getattr(row, key, None) is not None
        ))
        if not active:
            continue
        pattern_counter[active] += 1
        if active not in pattern_reba:
            pattern_reba[active] = []
        if row.avg_reba is not None:
            pattern_reba[active].append(float(row.avg_reba))

    total = sum(pattern_counter.values()) or 1
    top5 = pattern_counter.most_common(5)

    result = []
    for keys, count in top5:
        avg_reba_list = pattern_reba.get(keys, [0])
        avg_reba = round(sum(avg_reba_list) / len(avg_reba_list), 1) if avg_reba_list else 0.0
        result.append({
            "joints":      [KEY_TO_LABEL[k] for k in keys],
            "joints_keys": list(keys),
            "count":       count,
            "ratio":       round(count / total * 100, 1),
            "avg_reba":    avg_reba,
        })

    return result
