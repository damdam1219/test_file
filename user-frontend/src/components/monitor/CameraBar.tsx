import { Video, Shield, Wifi, WifiOff, LayoutGrid, Users, Move } from "lucide-react";
import "./CameraBar.css";

interface Props {
  cameraName: string;
  location: string;
  connected: boolean;
  personCount: number;
  detectionOn: boolean;
  onToggleDetection: (v: boolean) => void;
  gridMode: "single" | "quad";
  onToggleGrid: () => void;
}

export default function CameraBar({
  cameraName, location, connected,
  personCount, detectionOn, onToggleDetection,
  gridMode, onToggleGrid,
}: Props) {
  return (
    <div className="monitor-camerabar">
      <div className="monitor-camerabar__left">
        <Video size={14} className="monitor-camerabar__icon" />
        <span className="monitor-camerabar__name">{location} - {cameraName}</span>
        <span className="monitor-camerabar__badge monitor-camerabar__badge--safe">
          <Shield size={10} /> 안전
        </span>
        <span className={`monitor-camerabar__badge ${connected ? "monitor-camerabar__badge--connected" : "monitor-camerabar__badge--disconnected"}`}>
          {connected ? <Wifi size={10} /> : <WifiOff size={10} />}
          {connected ? "연결됨" : "연결 끊김"}
        </span>
      </div>

      <div className="monitor-camerabar__controls">
        <button className="monitor-camerabar__grid-btn" onClick={onToggleGrid}>
          <LayoutGrid size={13} />
          {gridMode === "single" ? "4분할" : "단일"}
        </button>
        <span className="monitor-camerabar__detection-label">작업자 감시 ON</span>
        <label className="monitor-camerabar__toggle">
          <input
            type="checkbox"
            checked={detectionOn}
            onChange={e => onToggleDetection(e.target.checked)}
          />
          <span className="monitor-camerabar__toggle-slider" />
        </label>
        <span className="monitor-camerabar__person-count">
          <Users size={13} /> {personCount}명
        </span>
      </div>
    </div>
  );
}
