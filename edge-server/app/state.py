import asyncio
from datetime import datetime
from typing import Optional
from fastapi import WebSocket


class SystemState:
    """엣지 서버 전역 상태 싱글톤"""

    _instance: Optional["SystemState"] = None

    def __new__(cls) -> "SystemState":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True

        # ─── 시스템 ──────────────────────────────────────────
        self.started_at: datetime = datetime.utcnow()

        # ─── 카메라 상태 ─────────────────────────────────────
        # { camera_id: { "connected": bool, "rtsp_url": str, "fps": float } }
        self.camera_status: dict[str, dict] = {}

        # ─── 추론 상태 ───────────────────────────────────────
        # { camera_id: bool }
        self.inference_running: dict[str, bool] = {}

        # ─── WebSocket 연결 관리 ─────────────────────────────
        # { camera_id: set[WebSocket] }
        self.ws_connections: dict[str, set[WebSocket]] = {}
        self._ws_lock: asyncio.Lock = asyncio.Lock()

    # ─── WebSocket 연결 추가/제거 ────────────────────────────
    async def add_ws(self, camera_id: str, ws: WebSocket) -> bool:
        """연결 추가. 전체 합산 MAX_WS_CONNECTIONS 초과 시 False 반환"""
        from app.config import settings

        async with self._ws_lock:
            # 죽은 연결 먼저 정리 (새로고침 시 이전 ws가 남아있는 문제 방지)
            for cid in list(self.ws_connections.keys()):
                dead = set()
                for existing_ws in self.ws_connections[cid]:
                    try:
                        if existing_ws.client_state.value >= 2:  # DISCONNECTED
                            dead.add(existing_ws)
                    except Exception:
                        dead.add(existing_ws)
                self.ws_connections[cid] -= dead

            total = sum(len(s) for s in self.ws_connections.values())
            if total >= settings.MAX_WS_CONNECTIONS:
                return False
            self.ws_connections.setdefault(camera_id, set()).add(ws)
            return True

    async def remove_ws(self, camera_id: str, ws: WebSocket) -> None:
        async with self._ws_lock:
            if camera_id in self.ws_connections:
                self.ws_connections[camera_id].discard(ws)

    def get_ws_count(self) -> int:
        return sum(len(s) for s in self.ws_connections.values())

    # ─── 카메라 상태 업데이트 ────────────────────────────────
    def set_camera_connected(self, camera_id: str, rtsp_url: str) -> None:
        self.camera_status[camera_id] = {
            "connected": True,
            "rtsp_url": rtsp_url,
            "fps": 0.0,
            "last_frame_at": None,
        }

    def set_camera_disconnected(self, camera_id: str) -> None:
        if camera_id in self.camera_status:
            self.camera_status[camera_id]["connected"] = False

    def update_fps(self, camera_id: str, fps: float) -> None:
        if camera_id in self.camera_status:
            self.camera_status[camera_id]["fps"] = fps
            self.camera_status[camera_id]["last_frame_at"] = datetime.utcnow()

    # ─── 추론 상태 ───────────────────────────────────────────
    def set_inference_running(self, camera_id: str, running: bool) -> None:
        self.inference_running[camera_id] = running

    # ─── 업타임 ─────────────────────────────────────────────
    @property
    def uptime_seconds(self) -> float:
        return (datetime.utcnow() - self.started_at).total_seconds()


# 싱글톤 인스턴스
system_state = SystemState()
