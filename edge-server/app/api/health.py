import time
from fastapi import APIRouter
from sqlalchemy import text

from app.database import AsyncSessionLocal
from app.state import system_state
from app.config import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check():
    checks = {}

    # ─── DB 체크 ────────────────────────────────────────────
    db_start = time.time()
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        checks["database"] = {
            "status": "ok",
            "latency_ms": round((time.time() - db_start) * 1000, 1),
        }
    except Exception as e:
        checks["database"] = {
            "status": "error",
            "latency_ms": None,
            "error": str(e),
        }

    # ─── 카메라 체크 ─────────────────────────────────────────
    camera_statuses = {}
    for cam_id, info in system_state.camera_status.items():
        camera_statuses[cam_id] = {
            "connected": info.get("connected", False),
            "fps": info.get("fps", 0.0),
            "last_frame_at": info.get("last_frame_at").isoformat()
                             if info.get("last_frame_at") else None,
        }

    checks["cameras"] = {
        "status": "ok" if camera_statuses else "no_cameras",
        "total": len(camera_statuses),
        "connected": sum(1 for c in camera_statuses.values() if c["connected"]),
        "detail": camera_statuses,
    }

    # ─── 추론 체크 ───────────────────────────────────────────
    inference_running = {k: v for k, v in system_state.inference_running.items() if v}
    checks["inference"] = {
        "status": "running" if inference_running else "idle",
        "active_cameras": list(inference_running.keys()),
    }

    # ─── WebSocket 체크 ──────────────────────────────────────
    checks["websocket"] = {
        "status": "ok",
        "active_connections": system_state.get_ws_count(),
        "max_connections": settings.MAX_WS_CONNECTIONS,
    }

    # ─── 전체 상태 판단 ──────────────────────────────────────
    if checks["database"]["status"] == "error":
        overall = "degraded"
    else:
        overall = "ok"

    return {
        "status": overall,
        "version": settings.APP_VERSION,
        "uptime_seconds": round(system_state.uptime_seconds, 1),
        "checks": checks,
    }
