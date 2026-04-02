import asyncio
import base64
import json
import logging
import os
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

_capture_tasks: dict[int, asyncio.Task] = {}

# 브라우저 재접속 대기 타임아웃 (초)
_STREAM_IDLE_TIMEOUT = 60


async def _get_camera_rtsp(camera_id: int) -> str | None:
    """DB에서 camera_id(int)로 rtsp_url 조회"""
    try:
        from sqlalchemy import select
        from app.models.camera import Camera
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Camera.rtsp_url, Camera.enabled).where(Camera.id == camera_id).limit(1)
            )
            row = result.one_or_none()
            if row is None:
                logger.warning(f"[camera:{camera_id}] DB에 등록되지 않은 카메라")
                return None
            if not row.enabled:
                logger.warning(f"[camera:{camera_id}] 비활성화된 카메라")
                return None
            return row.rtsp_url
    except Exception as e:
        logger.error(f"[camera:{camera_id}] RTSP URL 조회 실패: {e}")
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


async def _get_camera_info(camera_id: int) -> tuple[str, str]:
    """DB에서 camera name, zone 조회. 실패 시 빈 문자열 반환"""
    try:
        from sqlalchemy import select
        from app.models.camera import Camera
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Camera.name, Camera.zone).where(Camera.id == camera_id).limit(1)
            )
            row = result.one_or_none()
            if row:
                return row.name, row.zone
    except Exception:
        pass
    return "", ""


def _draw_snapshot_overlay(frame, detections: list) -> None:
    """
    스냅샷 저장용 오버레이: bbox + worker ID 표시.
    frame을 in-place로 수정.
    """
    for w in detections:
        bbox = w.get("bbox")
        track_id = w.get("track_id")
        reba = w.get("reba")
        if not bbox or len(bbox) != 4:
            continue

        bx, by, bw, bh = [int(v) for v in bbox]
        risk_level = reba.get("risk_level") if reba else None

        # 위험 등급별 색상 (BGR)
        if risk_level in ("VERY_HIGH", "HIGH"):
            color = (60, 60, 220)    # 빨강
            thickness = 3
        elif risk_level == "MEDIUM":
            color = (30, 165, 255)   # 주황
            thickness = 2
        else:
            color = (80, 200, 80)    # 초록
            thickness = 2

        # bbox 그리기
        cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), color, thickness)

        # Worker ID 라벨
        label = f"#{track_id}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.55
        font_thickness = 1
        (tw, th), _ = cv2.getTextSize(label, font, font_scale, font_thickness)
        label_y = by - 6 if by - 6 > th else by + bh + th + 4
        cv2.rectangle(frame, (bx, label_y - th - 4), (bx + tw + 6, label_y + 2), color, -1)
        cv2.putText(frame, label, (bx + 3, label_y - 2), font, font_scale, (255, 255, 255), font_thickness)

        # REBA 점수 표시
        if reba and reba.get("reba_score") is not None:
            reba_label = f"REBA:{reba['reba_score']}"
            (rw, rh), _ = cv2.getTextSize(reba_label, font, 0.45, 1)
            rx = bx + bw - rw - 4
            ry = by + bh - 4
            cv2.rectangle(frame, (rx - 2, ry - rh - 2), (rx + rw + 2, ry + 2), (0, 0, 0), -1)
            cv2.putText(frame, reba_label, (rx, ry), font, 0.45, color, 1)


async def _capture_loop(camera_id: int, rtsp_url: str) -> None:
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

    cam_key = str(camera_id)
    camera_name, camera_zone = await _get_camera_info(camera_id)
    reader = FrameReader(rtsp_url)
    system_state.set_camera_connected(cam_key, rtsp_url)

    latest_resized: list = [None]
    last_detections: list = [[]]

    # YOLO 추론 전용 스레드 시작 (asyncio event loop와 분리)
    stop_event = threading.Event()
    # 추론 간격: YOLO_INTERVAL 프레임마다 1회 → 실제 초당 추론 횟수 = STREAM_FPS / YOLO_INTERVAL
    inference_interval = settings.YOLO_INTERVAL / max(settings.STREAM_FPS, 1)
    inference_thread = threading.Thread(
        target=_inference_thread,
        args=(cam_key, latest_resized, last_detections, stop_event, inference_interval),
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

            clients = system_state.ws_connections.get(cam_key, set())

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
                system_state.update_fps(cam_key, round(fps, 1))
                fps_start = time.time()

            # 시각화
            current_detections = list(last_detections[0])
            annotated = detector.draw(frame, current_detections)
            if annotated is None:
                annotated = frame

            # JPEG 인코딩
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), settings.STREAM_JPEG_QUALITY]
            ok, buffer = cv2.imencode(".jpg", annotated, encode_param)
            if not ok:
                logger.warning(f"[{cam_key}] JPEG encoding failed, skipping frame")
                await asyncio.sleep(frame_interval)
                continue

            # frame payload — workers에 reba_score / risk_level / bbox 포함
            stream_w = settings.STREAM_WIDTH
            stream_h = settings.STREAM_HEIGHT
            workers_summary = []
            for w in current_detections:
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
                "fps":          system_state.camera_status.get(cam_key, {}).get("fps", 0),
                "workers":      workers_summary,
            })

            dead_clients = set()
            for ws in list(clients):
                try:
                    await ws.send_text(payload)
                except Exception:
                    dead_clients.add(ws)

            for ws in dead_clients:
                await system_state.remove_ws(cam_key, ws)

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
                    # timestamp를 ISO 문자열로 변환 + camera 정보 추가
                    for alert in all_alerts:
                        if isinstance(alert["timestamp"], datetime):
                            alert["timestamp"] = alert["timestamp"].isoformat()
                        alert["camera_id"]   = camera_id
                        alert["camera_name"] = camera_name
                        alert["camera_zone"] = camera_zone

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
                if db_alerts and camera_id is not None:
                    # 스냅샷 저장 (bbox + worker ID 오버레이)
                    base_frame = frame.copy()
                    _draw_snapshot_overlay(base_frame, last_detections[0])
                    snapshot_frame = base_frame
                    snapshot_dir = os.path.join(settings.SNAPSHOT_DIR, str(camera_id))
                    os.makedirs(snapshot_dir, exist_ok=True)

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

                                # 스냅샷 파일 저장
                                snap_filename = f"{ts_val.strftime('%Y%m%d_%H%M%S')}_{a['track_id']}.jpg"
                                snap_path = os.path.join(snapshot_dir, snap_filename)
                                try:
                                    cv2.imwrite(snap_path, snapshot_frame)
                                except Exception as snap_e:
                                    logger.warning(f"[{camera_id}] 스냅샷 저장 실패: {snap_e}")
                                    snap_path = None

                                db_alert = Alert(
                                    camera_id=camera_id,
                                    track_id=a["track_id"],
                                    alert_type=alert_type,
                                    alert_level=alert_level,
                                    message=a.get("message", ""),
                                    timestamp=ts_val,
                                    snapshot_path=snap_path,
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
            if now_log - last_fatigue_logged >= 30.0 and last_detections[0] and camera_id is not None:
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
                        camera_id=camera_id,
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
        system_state.set_camera_disconnected(cam_key)
        _capture_tasks.pop(camera_id, None)


@router.websocket("/ws/{camera_id}")
async def websocket_stream(camera_id: int, ws: WebSocket):
    await ws.accept()

    cam_key = str(camera_id)
    added = await system_state.add_ws(cam_key, ws)
    if not added:
        await ws.close(code=1008, reason="최대 연결 수 초과")
        return

    # DB에서 RTSP URL 조회
    rtsp_url = await _get_camera_rtsp(camera_id)
    if not rtsp_url:
        await ws.send_text('{"type":"error","message":"등록되지 않았거나 비활성화된 카메라입니다"}')
        await ws.close(code=1008, reason="카메라 없음")
        await system_state.remove_ws(cam_key, ws)
        return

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
        await system_state.remove_ws(cam_key, ws)
