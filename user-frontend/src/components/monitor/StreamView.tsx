import React from "react";
import { VideoOff, Loader } from "lucide-react";
import { useWebSocket } from "../../hooks/useWebSocket";
import type { WorkerSummary, WorkerFatigue } from "../../hooks/useWebSocket";
import "./StreamView.css";

const RISK_COLOR: Record<string, string> = {
  LOW:       "rgba(34, 197, 94, 0.85)",
  MEDIUM:    "rgba(245, 158, 11, 0.85)",
  HIGH:      "rgba(249, 115, 22, 0.85)",
  VERY_HIGH: "rgba(239, 68, 68, 0.9)",
};
const RISK_BG: Record<string, string> = {
  LOW:       "rgba(34, 197, 94, 0.12)",
  MEDIUM:    "rgba(245, 158, 11, 0.12)",
  HIGH:      "rgba(249, 115, 22, 0.12)",
  VERY_HIGH: "rgba(239, 68, 68, 0.15)",
};

interface Props {
  cameraId: number | string | null;
  cameraName: string;
  mode: "main" | "thumb";
  active?: boolean;
  onClick?: () => void;
  // main 모드 전용 — MonitorPage에서 내려주는 스트림 데이터
  frame?: string | null;
  fps?: number;
  connected?: boolean;
  connecting?: boolean;
  // main 모드 오버레이용
  workers?: WorkerSummary[];
  fatigueMap?: Record<number, WorkerFatigue>;
  selectedWorkerId?: number | null;
  onWorkerClick?: (trackId: number) => void;
  detectionOn?: boolean;
}

export default function StreamView({
  cameraId,
  cameraName,
  mode,
  active = true,
  onClick,
  // 외부에서 주입된 스트림 데이터 (main 모드)
  frame: frameProp,
  fps: fpsProp,
  connected: connectedProp,
  connecting: connectingProp,
  workers = [],
  fatigueMap = {},
  selectedWorkerId = null,
  onWorkerClick,
  detectionOn = true,
}: Props) {
  // thumb 모드는 자체 WebSocket 사용, main 모드는 props 우선
  const wsData = useWebSocket(
    mode === "thumb" ? (cameraId ?? "") : "",  // main이면 빈 문자열로 연결 안 함
    mode === "thumb" ? active : false,
  );

  const frame     = mode === "main" ? (frameProp     ?? null)  : wsData.frame;
  const fps       = mode === "main" ? (fpsProp       ?? 0)     : wsData.fps;
  const connected = mode === "main" ? (connectedProp ?? false) : wsData.connected;
  const connecting = mode === "main" ? (connectingProp ?? false) : wsData.connecting;

  const placeholderIcon = () => {
    if (!active) return <VideoOff className="monitor-stream__placeholder-icon" size={32} />;
    if (connecting) return <Loader className="monitor-stream__placeholder-icon monitor-stream__placeholder-icon--spin" size={32} />;
    if (connected && !frame) return <Loader className="monitor-stream__placeholder-icon monitor-stream__placeholder-icon--spin" size={32} />;
    return <VideoOff className="monitor-stream__placeholder-icon" size={32} />;
  };

  const placeholderText = () => {
    if (!active)  return "연결 대기 중";
    if (connecting) return "연결 시도 중...";
    if (connected && !frame) return "프레임 수신 중...";
    return "연결 실패";
  };

  // bbox 클릭 핸들러 (main 모드)
  const handleStreamClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (mode !== "main" || !onWorkerClick) {
      onClick?.();
      return;
    }
    if (workers.length === 0) {
      onWorkerClick(-1);
      return;
    }
    const rect = (e.currentTarget as HTMLDivElement).getBoundingClientRect();
    const rx = (e.clientX - rect.left) / rect.width;
    const ry = (e.clientY - rect.top) / rect.height;

    for (const w of workers) {
      if (!w.bbox) continue;
      const [x1, y1, x2, y2] = w.bbox;
      if (rx >= x1 && rx <= x2 && ry >= y1 && ry <= y2) {
        onWorkerClick(w.track_id);
        return;
      }
    }
    onWorkerClick(-1);
  };

  return (
    <div
      className={`monitor-stream monitor-stream--${mode}`}
      onClick={mode === "main" ? handleStreamClick : onClick}
    >
      {active && frame ? (
        <img
          className="monitor-stream__img"
          src={`data:image/jpeg;base64,${frame}`}
          alt="stream"
        />
      ) : (
        <div className="monitor-stream__placeholder">
          {placeholderIcon()}
          <span className="monitor-stream__placeholder-text">
            {placeholderText()}
          </span>
        </div>
      )}

      {/* 작업자 bbox 오버레이 (main 모드 + 프레임 있을 때 + 감시 ON일 때만) */}
      {mode === "main" && active && frame && detectionOn && workers.map(w => {
        if (!w.bbox) return null;
        const [x1, y1, x2, y2] = w.bbox;
        const level    = w.risk_level ?? "LOW";
        const color    = RISK_COLOR[level] ?? RISK_COLOR.LOW;
        const bg       = RISK_BG[level]    ?? RISK_BG.LOW;
        const isSelected = selectedWorkerId === w.track_id;
        const fatigue  = fatigueMap[w.track_id];

        return (
          <div
            key={w.track_id}
            className={`stream-overlay__box${isSelected ? " stream-overlay__box--selected" : ""}`}
            style={{
              left:        `${x1 * 100}%`,
              top:         `${y1 * 100}%`,
              width:       `${(x2 - x1) * 100}%`,
              height:      `${(y2 - y1) * 100}%`,
              borderColor: color,
              background:  bg,
            }}
          >
            <div className="stream-overlay__tag" style={{ background: color }}>
              <span className="stream-overlay__tag-id">#{w.track_id}</span>
              {w.reba_score !== null && (
                <span className="stream-overlay__tag-reba">R{w.reba_score}</span>
              )}
              {fatigue && (
                <span className="stream-overlay__tag-fatigue">
                  {fatigue.overall_fatigue.toFixed(0)}%
                </span>
              )}
            </div>
          </div>
        );
      })}

      {mode === "thumb" && (
        <div className="monitor-stream__thumb-label">{cameraName}</div>
      )}

      {mode === "main" && active && frame && (
        <div className="monitor-stream__fps-badge">{fps} FPS</div>
      )}
    </div>
  );
}
