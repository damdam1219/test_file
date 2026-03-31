import asyncio
import base64
import json
import logging
import time
import threading
from datetime import datetime, timezone
import cv2
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.state import system_state
from app.config import settings
from app.database import AsyncSessionLocal
from app.models.fatigue_log import FatigueLog
from app.models.alert import Alert, FatigueAlert, RepetitionAlert
from app.models.base import AlertTypeEnum, AlertLevelEnum
from app.services.analysis.fatigue_calculator import BodyPart

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])

_capture_tasks: dict[str, asyncio.Task] = {}
_camera_db_id_cache: dict[str, int | None] = {}  # camera_id(str) → DB id(int) 캐시

# 브라우저 재접속 대기 타임아웃 (초)
_STREAM_IDLE_TIMEOUT = 60


async def _resolve_camera_db_id(camera_id: str) -> int | None:
    """camera_id 문자열로 DB cameras.id 조회 (캐시 사용)"""
    if camera_id in _camera_db_id_cache:
        return _camera_db_id_cache[camera_id]
    try:
        from sqlalchemy import select
        from app.models.camera import Camera
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Camera.id).where(Camera.name == camera_id).limit(1)
            )
            row = result.scalar_one_or_none()
            _camera_db_id_cache[camera_id] = row
            return row
    except Exception as e:
        logger.error(f"[{camera_id}] camera DB id 조회 실패: {e}")
        return None


class FrameReader:
    """
    별도 스레드에서 RTSP를 읽고 최신 프레임만 유지.
    - 읽기 성공 시 목표 FPS에 맞게 sleep (CPU 스피닝 방지)
    - cap.read() 연속 실패 시 재연결 시도
    - latest_frame 접근은 threading.Lock으로 보호
    """

    _MAX_READ_FAIL    = 10   # 연속 실패 허용 횟수
    _RECONNECT_INTERVAL = 3  # 재연결 시도 간격 (초)
    _RECONNECT_MAX    = 10   # 1사이클 최대 재연결 시도 횟수
    _TARGET_FPS       = 30   # 읽기 목표 FPS (카메라 원본 FPS)

    def __init__(self, rtsp_url: str) -> None:
        self._rtsp_url = rtsp_url
        self._lock = threading.Lock()
        self._frame = None
        self._cap = self._open()
        self.running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    @property
    def latest_frame(self):
        with self._lock:
            return self._frame

    def _open(self) -> cv2.VideoCapture:
        import os
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
        cap = cv2.VideoCapture(self._rtsp_url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def _reconnect(self) -> None:
        """재연결 시도. 성공하면 바로 반환, 실패 시 반복"""
        logger.warning(f"[FrameReader] RTSP 재연결 시도: {self._rtsp_url}")
        while self.running:
            for attempt in range(1, self._RECONNECT_MAX + 1):
                if not self.running:
                    return
                self._cap.release()
                time.sleep(self._RECONNECT_INTERVAL)
                self._cap = self._open()
                ret, frame = self._cap.read()
                if ret:
                    with self._lock:
                        self._frame = frame
                    logger.info(f"[FrameReader] 재연결 성공 (시도 {attempt}회)")
                    return
                logger.warning(f"[FrameReader] 재연결 실패 ({attempt}/{self._RECONNECT_MAX})")

    def _read_loop(self) -> None:
        fail_count = 0
        frame_interval = 1.0 / self._TARGET_FPS
        while self.running:
            t0 = time.time()
            ret, frame = self._cap.read()
            if ret:
                with self._lock:
                    self._frame = frame
                fail_count = 0
                # 목표 FPS 유지 (남은 시간만큼 sleep → CPU 스피닝 방지)
                elapsed = time.time() - t0
                sleep_time = frame_interval - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)
            else:
                fail_count += 1
                time.sleep(0.05)  # 실패 시 짧게 대기
                if fail_count >= self._MAX_READ_FAIL:
                    fail_count = 0
                    self._reconnect()

    def stop(self) -> None:
        self.running = False
        self._cap.release()


def _inference_thread(
    camera_id: str,
    latest_resized: list,
    last_detections: list,
    stop_event: threading.Event,
    inference_interval: float,
) -> None:
    """
    YOLO 추론 전용 스레드 — asyncio event loop와 분리하여 블로킹 방지.
    YOLO model.track(persist=True)는 단일 스레드에서만 호출해야 상태가 안전함.
    """
    from app.inference.yolo_detector import get_detector
    from app.pipeline.frame_pipeline import process_frame
    from app.services.tracking.person_validation_filter import filter_detections
    from app.services.tracking.bytetrack_tracker import get_tracker
    from app.services.analysis.fatigue_calculator import get_fatigue_calculator_v2
    from app.services.analysis.repetition_detector import get_repetition_detector

    detector = get_detector()
    no_detection_count = 0
    MAX_NO_DETECTION_FRAMES = 150  # ~5초 (30fps 기준)

    while not stop_event.is_set():
        # 클라이언트 없으면 추론 건너뜀
        if not system_state.ws_connections.get(camera_id):
            time.sleep(0.5)
            continue

        frame = latest_resized[0]
        if frame is None:
            time.sleep(0.05)
            continue

        t0 = time.time()
        try:
            raw_detections = detector.detect(frame)
        except Exception as e:
            logger.error(f"[{camera_id}] YOLO 추론 오류: {e}")
            time.sleep(0.1)
            continue

        frame_h, frame_w = frame.shape[:2]
        filtered = filter_detections(raw_detections, frame_w, frame_h)

        if not filtered:
            no_detection_count += 1
            last_detections[0] = []
            if no_detection_count >= MAX_NO_DETECTION_FRAMES:
                logger.warning(f"[{camera_id}] {MAX_NO_DETECTION_FRAMES}프레임 연속 미감지 — 트래커/분석 초기화")
                tracker = get_tracker(camera_id)
                fatigue_calc_inst = get_fatigue_calculator_v2()
                rep_det_inst = get_repetition_detector()
                tracked_ids = [t.track_id for t in tracker._tracks]
                for tid in tracked_ids:
                    fatigue_calc_inst.worker_states.pop(tid, None)
                    rep_det_inst.worker_states.pop(tid, None)
                tracker.reset()
                no_detection_count = 0
        else:
            no_detection_count = 0
            ctx = process_frame(camera_id, filtered)
            detections = []
            for w in ctx.workers:
                detections.append({
                    "track_id":   w.track_id,
                    "bbox":       w.bbox,
                    "keypoints":  w.keypoints,
                    "confidence": w.confidence,
                    "reba":       w.reba,
                })
            last_detections[0] = detections

        # 목표 추론 간격 유지
        elapsed = time.time() - t0
        sleep_time = inference_interval - elapsed
        if sleep_time > 0:
            time.sleep(sleep_time)


async def _capture_loop(camera_id: str, rtsp_url: str) -> None:
    """
    스트리밍 루프.
    브라우저가 없어도 _STREAM_IDLE_TIMEOUT 초 동안 스트림 유지.
    타임아웃 초과 시 완전 종료.
    추론은 별도 스레드에서 실행 (asyncio event loop 블로킹 방지).
    """
    from app.services.analysis.fatigue_calculator import get_fatigue_calculator_v2
    from app.services.analysis.repetition_detector import get_repetition_detector
    from app.inference.yolo_detector import get_detector

    detector       = get_detector()
    fatigue_calc   = get_fatigue_calculator_v2()
    repetition_det = get_repetition_detector()

    reader = FrameReader(rtsp_url)
    system_state.set_camera_connected(camera_id, rtsp_url)
    db_camera_id: int | None = await _resolve_camera_db_id(camera_id)

    latest_resized: list = [None]
    last_detections: list = [[]]

    # YOLO 추론 전용 스레드 시작 (asyncio event loop와 분리)
    stop_event = threading.Event()
    # 추론 간격: YOLO_INTERVAL 프레임마다 1회 → 실제 초당 추론 횟수 = STREAM_FPS / YOLO_INTERVAL
    inference_interval = settings.YOLO_INTERVAL / max(settings.STREAM_FPS, 1)
    inference_thread = threading.Thread(
        target=_inference_thread,
        args=(camera_id, latest_resized, last_detections, stop_event, inference_interval),
        daemon=True,
    )
    inference_thread.start()

    frame_count = 0
    fps_start = time.time()
    frame_interval = 1.0 / settings.STREAM_FPS
    idle_since: float | None = None   # 클라이언트 없어진 시각
    last_fatigue_sent: float = 0.0    # 마지막 피로도 전송 시각
    last_fatigue_logged: float = 0.0  # 마지막 fatigue_logs DB 저장 시각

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
            if annotated is None:
                annotated = frame

            # JPEG 인코딩
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), settings.STREAM_JPEG_QUALITY]
            ok, buffer = cv2.imencode(".jpg", annotated, encode_param)
            if not ok:
                logger.warning(f"[{camera_id}] JPEG encoding failed, skipping frame")
                await asyncio.sleep(frame_interval)
                continue

            # frame payload — workers에 reba_score / risk_level / bbox 포함
            stream_w = settings.STREAM_WIDTH
            stream_h = settings.STREAM_HEIGHT
            workers_summary = []
            for w in last_detections[0]:
                reba = w.get("reba")
                bbox = w.get("bbox")  # [x, y, w, h] in pixel coords (yolo_detector 포맷)
                # bbox를 0~1 정규화 비율로 변환 (프론트에서 실제 렌더 크기에 맞게 스케일)
                bbox_norm = None
                if bbox and len(bbox) == 4:
                    bx, by, bw, bh = bbox
                    bbox_norm = [
                        round(bx / stream_w, 4),
                        round(by / stream_h, 4),
                        round((bx + bw) / stream_w, 4),
                        round((by + bh) / stream_h, 4),
                    ]
                workers_summary.append({
                    "track_id":   w["track_id"],
                    "reba_score": reba["reba_score"] if reba else None,
                    "risk_level": reba["risk_level"] if reba else None,
                    "bbox":       bbox_norm,
                })

            payload = json.dumps({
                "type":         "frame",
                "frame":        base64.b64encode(buffer).decode("utf-8"),
                "person_count": len(last_detections[0]),
                "fps":          system_state.camera_status.get(camera_id, {}).get("fps", 0),
                "workers":      workers_summary,
            })

            dead_clients = set()
            for ws in list(clients):
                try:
                    await ws.send_text(payload)
                except Exception:
                    dead_clients.add(ws)

            for ws in dead_clients:
                await system_state.remove_ws(camera_id, ws)

            # 1초마다 피로도 + 반복동작 계산 후 전송
            now = time.time()
            if now - last_fatigue_sent >= 1.0 and last_detections[0]:
                last_fatigue_sent = now
                ts = datetime.now(timezone.utc)

                fatigue_workers = []
                repetition_workers = []
                all_alerts = []  # 백엔드에서 생성된 모든 알림

                for w in last_detections[0]:
                    reba = w.get("reba")
                    track_id = w["track_id"]

                    # 피로도 계산
                    if reba is not None:
                        fatigue_result = fatigue_calc.update_worker_fatigue(
                            worker_id=track_id,
                            reba_result=reba,
                            timestamp=ts,
                        )
                        fatigue_workers.append({
                            "track_id":        track_id,
                            "overall_fatigue": fatigue_result["overall_fatigue"],
                            "body_parts":      fatigue_result["body_parts"],
                        })

                        # 피로도 알림 수집
                        if "alerts" in fatigue_result:
                            all_alerts.extend(fatigue_result["alerts"])

                        # 반복동작 감지 (joint_angles는 reba dict 내 포함)
                        joint_angles = reba.get("joint_angles")
                        if joint_angles:
                            rep_result = repetition_det.update(
                                worker_id=track_id,
                                joint_angles=joint_angles,
                                timestamp=ts,
                            )
                            if rep_result is not None:
                                repetition_workers.append({
                                    "track_id":             track_id,
                                    "repetition_count":     rep_result["repetition_count"],
                                    "pattern_duration":     rep_result["pattern_duration"],
                                    "similarity":           rep_result["similarity"],
                                    "alert_level":          rep_result["alert_level"],
                                    "repetition_type":      rep_result.get("repetition_type"),
                                    "repetition_type_name": rep_result.get("repetition_type_name"),
                                })

                                # 반복동작 알림 수집
                                if rep_result["alert_level"]:
                                    all_alerts.append({
                                        "track_id": track_id,
                                        "level": rep_result["alert_level"],
                                        "type": "repetition",
                                        "timestamp": ts,
                                        "message": f"작업자 #{track_id} {rep_result.get('repetition_type_name', '반복동작')} {rep_result['repetition_count']}회 감지"
                                    })

                if fatigue_workers:
                    fatigue_payload = json.dumps({
                        "type":    "fatigue",
                        "workers": fatigue_workers,
                    })
                    for ws in list(clients):
                        try:
                            await ws.send_text(fatigue_payload)
                        except Exception:
                            pass

                if repetition_workers:
                    repetition_payload = json.dumps({
                        "type":    "repetition",
                        "workers": repetition_workers,
                    })
                    for ws in list(clients):
                        try:
                            await ws.send_text(repetition_payload)
                        except Exception:
                            pass

                # 알림 전송 (백엔드에서 생성된 알림만)
                if all_alerts:
                    # timestamp를 ISO 문자열로 변환
                    for alert in all_alerts:
                        if isinstance(alert["timestamp"], datetime):
                            alert["timestamp"] = alert["timestamp"].isoformat()

                    alerts_payload = json.dumps({
                        "type":   "alerts",
                        "alerts": all_alerts,
                    })
                    for ws in list(clients):
                        try:
                            await ws.send_text(alerts_payload)
                        except Exception:
                            pass

                # ── DB 저장: 알림 → alerts / fatigue_alerts / repetition_alerts ──
                db_alerts = all_alerts
                if db_alerts and db_camera_id is not None:
                    try:
                        async with AsyncSessionLocal() as db_session:
                            for a in db_alerts:
                                ts_val = a["timestamp"]
                                if isinstance(ts_val, str):
                                    ts_val = datetime.fromisoformat(ts_val)
                                try:
                                    alert_type = AlertTypeEnum(a["type"])
                                    alert_level = AlertLevelEnum(a["level"])
                                except ValueError:
                                    continue
                                db_alert = Alert(
                                    camera_id=db_camera_id,
                                    track_id=a["track_id"],
                                    alert_type=alert_type,
                                    alert_level=alert_level,
                                    message=a.get("message", ""),
                                    timestamp=ts_val,
                                )
                                db_session.add(db_alert)
                                await db_session.flush()  # id 생성

                                if a["type"] == "fatigue":
                                    db_session.add(FatigueAlert(
                                        alert_id=db_alert.id,
                                        fatigue_pct=a.get("fatigue", 0.0),
                                        accumulated_min=0.0,
                                        avg_reba=0.0,
                                        peak_reba=0,
                                        primary_body_part=a.get("body_part"),
                                    ))
                                elif a["type"] == "repetition":
                                    db_session.add(RepetitionAlert(
                                        alert_id=db_alert.id,
                                        repetition_count=a.get("repetition_count", 0),
                                        pattern_duration=a.get("pattern_duration", 0.0),
                                        rep_per_min=0.0,
                                        dtw_similarity=a.get("similarity", 0.0),
                                        body_part=a.get("body_part"),
                                    ))
                            await db_session.commit()
                    except Exception as e:
                        logger.error(f"[{camera_id}] 알림 DB 저장 오류: {e}")

            # ── DB 저장: fatigue_logs — 30초마다 현재 피로도 스냅샷 ──
            now_log = time.time()
            if now_log - last_fatigue_logged >= 30.0 and last_detections[0] and db_camera_id is not None:
                last_fatigue_logged = now_log
                snapshot = []
                for w in last_detections[0]:
                    track_id = w["track_id"]
                    w_state = fatigue_calc.worker_states.get(track_id)
                    if w_state is None:
                        continue
                    reba = w.get("reba")
                    bp = w_state.body_parts
                    fatigue_values = {
                        "neck":      bp[BodyPart.NECK].fatigue,
                        "trunk":     bp[BodyPart.TRUNK].fatigue,
                        "legs":      bp[BodyPart.LEGS].fatigue,
                        "upper_arm": bp[BodyPart.UPPER_ARM].fatigue,
                        "lower_arm": bp[BodyPart.LOWER_ARM].fatigue,
                        "wrist":     bp[BodyPart.WRIST].fatigue,
                    }
                    primary = max(fatigue_values, key=fatigue_values.get)
                    avg_reba = reba["reba_score"] if reba else 0
                    snapshot.append(FatigueLog(
                        camera_id=db_camera_id,
                        track_id=track_id,
                        fatigue_pct=round(w_state.overall_fatigue, 2),
                        accumulated_min=round(w_state.total_work_time / 60.0, 4),
                        avg_reba=float(avg_reba),
                        peak_reba=int(avg_reba),
                        neck_fatigue=round(fatigue_values["neck"], 2),
                        trunk_fatigue=round(fatigue_values["trunk"], 2),
                        legs_fatigue=round(fatigue_values["legs"], 2),
                        upper_arm_fatigue=round(fatigue_values["upper_arm"], 2),
                        lower_arm_fatigue=round(fatigue_values["lower_arm"], 2),
                        wrist_fatigue=round(fatigue_values["wrist"], 2),
                        primary_body_part=primary,
                    ))
                if snapshot:
                    try:
                        async with AsyncSessionLocal() as db_session:
                            db_session.add_all(snapshot)
                            await db_session.commit()
                        logger.debug(f"[{camera_id}] fatigue_logs {len(snapshot)}건 저장")
                    except Exception as e:
                        logger.error(f"[{camera_id}] fatigue_logs DB 저장 오류: {e}")

            elapsed = time.time() - loop_start
            await asyncio.sleep(max(frame_interval - elapsed, 0))

    finally:
        stop_event.set()
        inference_thread.join(timeout=3.0)  # 최대 3초 대기 후 daemon thread 강제 종료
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
