import { useState, useEffect } from "react";
import { useWebSocket } from "../hooks/useWebSocket";
import { authFetch } from "../api";
import { Move, X } from "lucide-react";
import CameraBar from "../components/monitor/CameraBar";
import StreamView from "../components/monitor/StreamView";
import StatBar from "../components/monitor/StatBar";
import WorkerPanel from "../components/monitor/WorkerPanel";
import AlertPanel from "../components/monitor/AlertPanel";
import ActionButtons from "../components/monitor/ActionButtons";
import PTZModal from "../components/monitor/PTZModal";
import "./MonitorPage.css";

interface CameraInfo {
  id: number;
  name: string;
  zone: string;
  rtsp_url: string;
  enabled: boolean;
  description: string | null;
}

type GridMode = "single" | "quad";

export interface AlertItem {
  id: string;
  track_id: number;
  level: "warning" | "danger";
  type: "fatigue" | "repetition" | "reba";
  message: string;
  timestamp: number;
  camera_id?: number;
  camera_name?: string;
  camera_zone?: string;
}


export default function MonitorPage() {
  const [cameras,           setCameras]           = useState<CameraInfo[]>([]);
  const [gridMode,          setGridMode]          = useState<GridMode>("single");
  const [selectedCam,       setSelectedCam]       = useState<number | null>(null);
  const [detectionOn,       setDetectionOn]       = useState(true);
  const [alerts,            setAlerts]            = useState<AlertItem[]>([]);
  const [selectedWorkerId,  setSelectedWorkerId]  = useState<number | null>(null);
  const [ptzOpen,           setPtzOpen]           = useState(false);

  useEffect(() => {
    authFetch("/cameras")
      .then((r) => r.ok ? r.json() : [])
      .then((list: CameraInfo[]) => {
        setCameras(list);
        if (list.length > 0) setSelectedCam(list[0].id);
      })
      .catch(() => {});
  }, []);

  const selectedCamera = cameras.find(c => c.id === selectedCam) ?? null;
  const { frame, fps, personCount, connected, connecting, workers, fatigueMap, repetitionMap, backendAlerts } =
    useWebSocket(selectedCam ?? 0, selectedCamera?.enabled ?? false);
  const otherCameras = cameras.filter(c => c.id !== selectedCam);

  const avgFatigue = (() => {
    const values = Object.values(fatigueMap).map(w => w.overall_fatigue);
    if (values.length === 0) return 0;
    return parseFloat((values.reduce((s, v) => s + v, 0) / values.length).toFixed(1));
  })();

  // 백엔드 알림 수신 (모든 알림 로직은 백엔드에서 관리)
  useEffect(() => {
    if (backendAlerts.length > 0) {
      const newAlerts: AlertItem[] = backendAlerts.map(alert => ({
        id: `${Date.now()}-${Math.random()}`,
        track_id: alert.track_id,
        level: alert.level,
        type: alert.type,
        message: alert.message,
        timestamp: typeof alert.timestamp === 'string'
          ? new Date(alert.timestamp).getTime()
          : alert.timestamp instanceof Date
          ? alert.timestamp.getTime()
          : Date.now(),
        camera_id:   alert.camera_id,
        camera_name: alert.camera_name,
        camera_zone: alert.camera_zone,
      }));

      setAlerts(prev => [...newAlerts, ...prev].slice(0, 100));
    }
  }, [backendAlerts]);

  return (
    <div className="monitor-page">
      <div className="monitor-page__body">
        <div className="monitor-page__video-area">

          {/* CameraBar — video-area 폭과 동일 */}
          <CameraBar
            cameraName={selectedCamera?.name ?? ""}
            location={selectedCamera?.zone ?? ""}
            connected={connected}
            personCount={personCount}
            detectionOn={detectionOn}
            onToggleDetection={setDetectionOn}
            gridMode={gridMode}
            onToggleGrid={() => setGridMode(m => m === "single" ? "quad" : "single")}
          />

          {gridMode === "single" ? (
            <div className="monitor-page__single-layout">
              <div className="monitor-page__main">
                <StreamView
                  cameraId={selectedCam}
                  cameraName={selectedCamera?.name ?? ""}
                  active={selectedCamera?.enabled}
                  mode="main"
                  frame={frame}
                  fps={fps}
                  connected={connected}
                  connecting={connecting}
                  workers={workers}
                  fatigueMap={fatigueMap}
                  selectedWorkerId={selectedWorkerId}
                  onWorkerClick={(id: number) => setSelectedWorkerId(id === -1 ? null : id)}
                  detectionOn={detectionOn}
                />
                
                <button 
                  className={`ptz-floating-btn ${ptzOpen ? "ptz-floating-btn--open" : ""}`}
                  onClick={() => setPtzOpen(!ptzOpen)}
                  title={ptzOpen ? "PTZ 제어 닫기" : "PTZ 제어 열기"}
                >
                  {ptzOpen ? <X size={22} /> : <Move size={22} />}
                </button>

                {ptzOpen && (
                  <PTZModal
                    cameraId={selectedCam}
                    cameraName={selectedCamera?.name ?? ""}
                    onClose={() => setPtzOpen(false)}
                  />
                )}
              </div>
              {otherCameras.length > 0 && (
                <div className="monitor-page__thumbs">
                  {otherCameras.map(cam => (
                    <div key={cam.id} className="monitor-page__thumb-item">
                      <StreamView
                        cameraId={cam.id}
                        cameraName={cam.name}
                        active={cam.enabled}
                        mode="thumb"
                        onClick={() => setSelectedCam(cam.id)}
                      />
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className={`monitor-page__grid monitor-page__grid--${Math.min(cameras.length, 4)}`}>
              {Array.from({ length: Math.max(cameras.length, 4) }).map((_, i) => {
                const cam = cameras[i];
                return cam ? (
                  <StreamView
                    key={cam.id}
                    cameraId={cam.id}
                    cameraName={cam.name}
                    active={cam.enabled}
                    mode="thumb"
                    onClick={() => {
                      setSelectedCam(cam.id);
                      setGridMode("single");
                    }}
                  />
                ) : (
                  <div key={i} className="monitor-page__grid-empty" />
                );
              })}
            </div>
          )}
        </div>

        <aside className="monitor-page__sidebar">
          <StatBar totalWorkers={personCount} riskZoneCount={0} avgFatigue={avgFatigue} />
          <WorkerPanel
            workers={workers}
            fatigueMap={fatigueMap}
            repetitionMap={repetitionMap}
            selectedWorkerId={selectedWorkerId}
            onWorkerSelect={setSelectedWorkerId}
          />
          <AlertPanel
            alerts={alerts}
            onDismiss={(id) => setAlerts(prev => prev.filter(a => a.id !== id))}
          />
          <ActionButtons />
        </aside>
      </div>
    </div>
  );
}
