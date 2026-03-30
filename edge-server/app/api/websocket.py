import asyncio
import base64
import json
import time
import threading
import cv2
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.state import system_state
from app.config import settings

router = APIRouter(tags=["websocket"])

_capture_tasks: dict[str, asyncio.Task] = {}

# 브라우저 재접속 대기 타임아웃 (초)
_STREAM_IDLE_TIMEOUT = 300


class FrameReader:
    """
    별도 스레드에서 RTSP를 계속 읽고 최신 프레임만 유지.
    cap.read() 실패 10회 → 3초 간격 최대 10회 재연결 시도 (무한 반복)
    """

    _MAX_READ_FAIL = 3        # 연속 실패 허용 횟수 (빠른 재연결)
    _RECONNECT_INTERVAL = 1   # 재연결 간격 (초)
    _RECONNECT_MAX = 10       # 1사이클 최대 재연결 시도 횟수

    def __init__(self, rtsp_url: str) -> None:
        self._rtsp_url = rtsp_url
        self._cap = self._open()
        self.latest_frame = None
        self.running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def _open(self) -> cv2.VideoCapture:
        import os
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
        cap = cv2.VideoCapture(self._rtsp_url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def _reconnect(self) -> None:
        """3초 간격 최대 10회 재연결 시도, 실패 시 사이클 반복"""
        while self.running:
            for _ in range(1, self._RECONNECT_MAX + 1):
                if not self.running:
                    return
                self._cap.release()
                time.sleep(self._RECONNECT_INTERVAL)
                self._cap = self._open()
                # isOpened()가 아닌 실제 프레임 읽기로 성공 판단
                ret, frame = self._cap.read()
                if ret:
                    self.latest_frame = frame  # 첫 프레임 즉시 반영
                    return  # 재연결 성공
            # 한 사이클(10회) 실패 → 다시 시도

    def _read_loop(self) -> None:
        fail_count = 0
        while self.running:
            ret, frame = self._cap.read()
            if ret:
                self.latest_frame = frame
                fail_count = 0
            else:
                fail_count += 1
                if fail_count >= self._MAX_READ_FAIL:
                    fail_count = 0
                    self._reconnect()

    def stop(self) -> None:
        self.running = False
        self._cap.release()


async def _inference_loop(
    camera_id: str,
    latest_resized: list,       # 스트리밍 루프에서 리사이즈된 프레임 공유
    last_detections: list,
) -> None:
    """YOLO 추론 전용 루프 — 리사이즈된 프레임으로 추론해서 좌표 일치"""
    from app.inference.yolo_detector import get_detector
    detector = get_detector()

    while True:
        if not system_state.ws_connections.get(camera_id):
            break

        frame = latest_resized[0]
        if frame is None:
            await asyncio.sleep(0.01)
            continue

        from app.pipeline.frame_pipeline import process_frame
        raw_detections = await asyncio.get_event_loop().run_in_executor(
            None, detector.detect, frame
        )
        # REBA 계산
        ctx = process_frame(camera_id, raw_detections)

        # draw()에 reba 결과를 포함한 형태로 변환
        detections = []
        for w in ctx.workers:
            d = {
                "track_id":   w.track_id,
                "bbox":       w.bbox,
                "keypoints":  w.keypoints,
                "confidence": w.confidence,
                "reba":       w.reba,
            }
            detections.append(d)
        last_detections[0] = detections

        await asyncio.sleep(0)


async def _capture_loop(camera_id: str, rtsp_url: str) -> None:
    """
    스트리밍 루프.
    브라우저가 없어도 _STREAM_IDLE_TIMEOUT 초 동안 스트림 유지.
    타임아웃 초과 시 완전 종료.
    """
    from app.inference.yolo_detector import get_detector
    detector = get_detector()

    reader = FrameReader(rtsp_url)
    system_state.set_camera_connected(camera_id, rtsp_url)

    latest_resized: list = [None]   # 리사이즈된 프레임 공유 (추론 루프와 동기화)
    last_detections: list = [[]]
    inference_task = asyncio.create_task(
        _inference_loop(camera_id, latest_resized, last_detections)
    )

    frame_count = 0
    fps_start = time.time()
    frame_interval = 1.0 / settings.STREAM_FPS
    idle_since: float | None = None   # 클라이언트 없어진 시각

    try:
        while True:
            loop_start = time.time()

            clients = system_state.ws_connections.get(camera_id, set())

            if not clients:
                # 클라이언트 없음 — 타이머 시작
                if idle_since is None:
                    idle_since = time.time()
                elif time.time() - idle_since >= _STREAM_IDLE_TIMEOUT:
                    # 300초 초과 → 스트림 완전 종료
                    break
                await asyncio.sleep(1)
                continue
            else:
                # 클라이언트 재접속 → 타이머 리셋
                idle_since = None

            frame = reader.latest_frame
            if frame is None:
                await asyncio.sleep(0.01)
                continue

            frame = cv2.resize(frame, (settings.STREAM_WIDTH, settings.STREAM_HEIGHT))
            latest_resized[0] = frame  # 추론 루프에 리사이즈된 프레임 전달
            frame_count += 1

            # FPS 계산
            if frame_count % 30 == 0:
                elapsed = time.time() - fps_start
                fps = 30 / elapsed if elapsed > 0 else 0
                system_state.update_fps(camera_id, round(fps, 1))
                fps_start = time.time()

            # 시각화
            annotated = detector.draw(frame, last_detections[0])

            # JPEG 인코딩
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), settings.STREAM_JPEG_QUALITY]
            _, buffer = cv2.imencode(".jpg", annotated, encode_param)

            payload = json.dumps({
                "type": "frame",
                "frame": base64.b64encode(buffer).decode("utf-8"),
                "person_count": len(last_detections[0]),
                "fps": system_state.camera_status.get(camera_id, {}).get("fps", 0),
            })

            dead_clients = set()
            for ws in list(clients):
                try:
                    await ws.send_text(payload)
                except Exception:
                    dead_clients.add(ws)

            for ws in dead_clients:
                await system_state.remove_ws(camera_id, ws)

            elapsed = time.time() - loop_start
            await asyncio.sleep(max(frame_interval - elapsed, 0))

    finally:
        inference_task.cancel()
        reader.stop()
        system_state.set_camera_disconnected(camera_id)
        _capture_tasks.pop(camera_id, None)


@router.websocket("/ws/{camera_id}")
async def websocket_stream(camera_id: str, ws: WebSocket):
    await ws.accept()

    added = await system_state.add_ws(camera_id, ws)
    if not added:
        await ws.close(code=1008, reason="최대 연결 수 초과")
        return

    # TODO: 운영 시 DB에서 camera_id로 RTSP URL 조회하도록 변경
    rtsp_url = settings.TEST_CAMERA_RTSP_URL

    # 스트림이 살아있으면 재사용, 없으면 새로 시작
    if camera_id not in _capture_tasks or _capture_tasks[camera_id].done():
        task = asyncio.create_task(_capture_loop(camera_id, rtsp_url))
        _capture_tasks[camera_id] = task

    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await system_state.remove_ws(camera_id, ws)
