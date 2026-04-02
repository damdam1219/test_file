"""
PTZ 카메라 제어 API 라우터

프론트엔드 ptz.ts 에서 호출하는 엔드포인트:
  POST /api/cameras/{camera_id}/ptz/move         — 이동 시작
  POST /api/cameras/{camera_id}/ptz/stop         — 이동 정지
  POST /api/cameras/{camera_id}/ptz/zoom         — 줌 인/아웃
  POST /api/cameras/{camera_id}/ptz/preset/goto  — 프리셋 이동
  POST /api/cameras/{camera_id}/ptz/speed        — 속도 설정 (상태 저장)
"""

import threading

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.auth import get_current_user
from app.models.user import User
from app.services.ptz.hikvision_ptz import (
    ptz_move,
    ptz_stop,
    ptz_zoom,
    ptz_goto_preset,
    get_camera_credentials,
)

router = APIRouter(prefix="/api/cameras", tags=["ptz"])

# 카메라별 속도 상태 (메모리 캐시; 추후 DB/Redis로 이관 가능)
_camera_speed: dict[str, dict[str, int]] = {}
_speed_lock = threading.Lock()


# ── Request 스키마 ──────────────────────────────────────────

class MoveRequest(BaseModel):
    action:     str = Field(..., description="up|down|left|right|leftup|rightup|leftdown|rightdown")
    pan_speed:  int = Field(50, ge=1, le=100)
    tilt_speed: int = Field(50, ge=1, le=100)


class ZoomRequest(BaseModel):
    direction: str = Field(..., description="in | out")
    speed:     int = Field(50, ge=1, le=100)


class PresetRequest(BaseModel):
    preset_id: int = Field(..., ge=1, le=255)


class SpeedRequest(BaseModel):
    pan_speed:  int = Field(50, ge=1, le=100)
    tilt_speed: int = Field(50, ge=1, le=100)
    zoom_speed: int = Field(50, ge=1, le=100)


# ── 헬퍼 ───────────────────────────────────────────────────

def _get_speed(camera_id: str) -> dict[str, int]:
    with _speed_lock:
        return dict(_camera_speed.get(camera_id, {"pan": 50, "tilt": 50, "zoom": 50}))


def _http_error(status: int, camera_id: str, action: str) -> None:
    if status not in (200, 201, 204):
        raise HTTPException(
            status_code=502,
            detail=f"카메라({camera_id}) PTZ {action} 실패 (ISAPI status {status})",
        )


# ── 엔드포인트 ─────────────────────────────────────────────

@router.post("/{camera_id}/ptz/move")
async def move(camera_id: str, body: MoveRequest, _: User = Depends(get_current_user)):
    ip, user, pw = get_camera_credentials(camera_id)
    speed = _get_speed(camera_id)
    pan_s  = body.pan_speed  or speed["pan"]
    tilt_s = body.tilt_speed or speed["tilt"]
    status = await ptz_move(ip, user, pw, body.action, pan_s, tilt_s)
    _http_error(status, camera_id, "move")
    return {"ok": True, "action": body.action}


@router.post("/{camera_id}/ptz/stop")
async def stop(camera_id: str, _: User = Depends(get_current_user)):
    ip, user, pw = get_camera_credentials(camera_id)
    status = await ptz_stop(ip, user, pw)
    _http_error(status, camera_id, "stop")
    return {"ok": True}


@router.post("/{camera_id}/ptz/zoom")
async def zoom(camera_id: str, body: ZoomRequest, _: User = Depends(get_current_user)):
    ip, user, pw = get_camera_credentials(camera_id)
    speed  = _get_speed(camera_id)
    zoom_s = body.speed or speed["zoom"]
    status = await ptz_zoom(ip, user, pw, body.direction, zoom_s)
    _http_error(status, camera_id, "zoom")
    return {"ok": True, "direction": body.direction}


@router.post("/{camera_id}/ptz/preset/goto")
async def goto_preset(camera_id: str, body: PresetRequest, _: User = Depends(get_current_user)):
    ip, user, pw = get_camera_credentials(camera_id)
    status = await ptz_goto_preset(ip, user, pw, body.preset_id)
    _http_error(status, camera_id, f"preset/{body.preset_id}/goto")
    return {"ok": True, "preset_id": body.preset_id}


@router.post("/{camera_id}/ptz/speed")
async def set_speed(camera_id: str, body: SpeedRequest, _: User = Depends(get_current_user)):
    with _speed_lock:
        _camera_speed[camera_id] = {
            "pan":  body.pan_speed,
            "tilt": body.tilt_speed,
            "zoom": body.zoom_speed,
        }
        speed_copy = dict(_camera_speed[camera_id])
    return {"ok": True, "speed": speed_copy}
