import { useState } from "react";
import { useWebSocket } from "../hooks/useWebSocket";
import CameraBar from "../components/monitor/CameraBar";
import StreamView from "../components/monitor/StreamView";
import StatBar from "../components/monitor/StatBar";
import WorkerPanel from "../components/monitor/WorkerPanel";
import AlertPanel from "../components/monitor/AlertPanel";
import ActionButtons from "../components/monitor/ActionButtons";
import { TEST_CAMERAS } from "../api";
import "./MonitorPage.css";

const CAMERAS = TEST_CAMERAS;
type GridMode = "single" | "quad";

export default function MonitorPage() {
  const [gridMode,    setGridMode]    = useState<GridMode>("single");
  const [selectedCam, setSelectedCam] = useState(CAMERAS[0].id);
  const [detectionOn, setDetectionOn] = useState(true);

  const selectedCamera = CAMERAS.find(c => c.id === selectedCam) ?? CAMERAS[0];
  const { personCount, connected } = useWebSocket(selectedCam, selectedCamera.active);
  const otherCameras = CAMERAS.filter(c => c.id !== selectedCam);

  return (
    <div className="monitor-page">
      <div className="monitor-page__body">
        <div className="monitor-page__video-area">

          {/* CameraBar — video-area 폭과 동일 */}
          <CameraBar
            cameraName={selectedCamera.name}
            location={selectedCamera.location}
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
                  cameraName={selectedCamera.name}
                  active={selectedCamera.active}
                  mode="main"
                />
              </div>
              {otherCameras.length > 0 && (
                <div className="monitor-page__thumbs">
                  {otherCameras.map(cam => (
                    <div key={cam.id} className="monitor-page__thumb-item">
                      <StreamView
                        cameraId={cam.id}
                        cameraName={cam.name}
                        active={cam.active}
                        mode="thumb"
                        onClick={() => setSelectedCam(cam.id)}
                      />
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className={`monitor-page__grid monitor-page__grid--${Math.min(CAMERAS.length, 4)}`}>
              {Array.from({ length: Math.max(CAMERAS.length, 4) }).map((_, i) => {
                const cam = CAMERAS[i];
                return cam ? (
                  <StreamView
                    key={cam.id}
                    cameraId={cam.id}
                    cameraName={cam.name}
                    active={cam.active}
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
          <StatBar totalWorkers={personCount} riskZoneCount={0} avgReba={0} />
          <WorkerPanel personCount={personCount} />
          <AlertPanel />
          <ActionButtons />
        </aside>
      </div>
    </div>
  );
}
