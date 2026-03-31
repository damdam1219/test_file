"""
Hikvision ISAPI PTZ 제어 서비스

지원 기능:
- 연속 이동 (상/하/좌/우 + 대각선)
- 이동 정지
- 줌 인/아웃
- 프리셋 이동

Hikvision ISAPI 엔드포인트:
- 연속 이동/정지 : PUT /ISAPI/PTZCtrl/channels/1/continuous
- 프리셋 이동   : PUT /ISAPI/PTZCtrl/channels/1/presets/{id}/goto
"""

import asyncio
import functools
import requests
from requests.auth import HTTPDigestAuth

from app.config import settings


# 방향 → (pan, tilt) 부호 매핑
_DIRECTION_MAP: dict[str, tuple[int, int]] = {
    "up":        ( 0,  1),
    "down":      ( 0, -1),
    "left":      (-1,  0),
    "right":     ( 1,  0),
    "leftup":    (-1,  1),
    "rightup":   ( 1,  1),
    "leftdown":  (-1, -1),
    "rightdown": ( 1, -1),
}

_CHANNEL = 1  # Hikvision 채널 번호


def _base_url(ip: str) -> str:
    return f"http://{ip}/ISAPI/PTZCtrl/channels/{_CHANNEL}"


def _auth(user: str, password: str) -> HTTPDigestAuth:
    return HTTPDigestAuth(user, password)


def _continuous_xml(pan: int, tilt: int, zoom: int) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<PTZData>"
        f"<pan>{pan}</pan>"
        f"<tilt>{tilt}</tilt>"
        f"<zoom>{zoom}</zoom>"
        "</PTZData>"
    )


def _put_sync(url: str, xml: str, user: str, password: str, timeout: int = 5) -> int:
    """동기 PUT 요청 — run_in_executor 로 감싸서 사용."""
    resp = requests.put(
        url,
        data=xml.encode("utf-8"),
        headers={"Content-Type": "application/xml"},
        auth=_auth(user, password),
        timeout=timeout,
    )
    return resp.status_code


async def _put_async(url: str, xml: str, user: str, password: str) -> int:
    """비동기 래퍼: 이벤트 루프를 블로킹하지 않도록 스레드풀에서 실행."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None,
        functools.partial(_put_sync, url, xml, user, password),
    )


# ─────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────

async def ptz_move(
    ip: str,
    user: str,
    password: str,
    direction: str,
    pan_speed: int = 50,
    tilt_speed: int = 50,
) -> int:
    """카메라를 지정 방향으로 연속 이동."""
    sign = _DIRECTION_MAP.get(direction, (0, 0))
    pan  = sign[0] * max(1, min(100, pan_speed))
    tilt = sign[1] * max(1, min(100, tilt_speed))
    xml  = _continuous_xml(pan, tilt, 0)
    return await _put_async(f"{_base_url(ip)}/continuous", xml, user, password)


async def ptz_stop(ip: str, user: str, password: str) -> int:
    """카메라 이동 정지 (pan/tilt/zoom 모두 0)."""
    xml = _continuous_xml(0, 0, 0)
    return await _put_async(f"{_base_url(ip)}/continuous", xml, user, password)


async def ptz_zoom(
    ip: str,
    user: str,
    password: str,
    direction: str,
    speed: int = 50,
) -> int:
    """줌 인/아웃 (direction: 'in' | 'out')."""
    zoom_val = max(1, min(100, speed)) * (1 if direction == "in" else -1)
    xml = _continuous_xml(0, 0, zoom_val)
    return await _put_async(f"{_base_url(ip)}/continuous", xml, user, password)


async def ptz_goto_preset(
    ip: str,
    user: str,
    password: str,
    preset_id: int,
) -> int:
    """저장된 프리셋 위치로 이동."""
    url = f"{_base_url(ip)}/presets/{preset_id}/goto"
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<PTZData><PresetID>{preset_id}</PresetID></PTZData>"
    )
    return await _put_async(url, xml, user, password)


# ─────────────────────────────────────────────────────────────
# camera_id → 카메라 설정 조회 헬퍼
# (추후 DB 연동으로 교체)
# ─────────────────────────────────────────────────────────────

def get_camera_credentials(camera_id: str) -> tuple[str, str, str]:
    """camera_id로 (ip, user, password) 반환. 현재는 단일 테스트 카메라."""
    return (
        settings.TEST_CAMERA_IP,
        settings.TEST_CAMERA_USER,
        settings.TEST_CAMERA_PASSWORD,
    )
