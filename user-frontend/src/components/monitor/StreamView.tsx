import { VideoOff, Loader } from "lucide-react";
import { useWebSocket } from "../../hooks/useWebSocket";
import "./StreamView.css";

interface Props {
  cameraId: string;
  cameraName: string;
  mode: "main" | "thumb";
  active?: boolean;
  onClick?: () => void;
}

export default function StreamView({ cameraId, cameraName, mode, active = true, onClick }: Props) {
  const { frame, fps, connected } = useWebSocket(cameraId, active);

  return (
    <div
      className={`monitor-stream monitor-stream--${mode}`}
      onClick={onClick}
    >
      {active && frame ? (
        <img
          className="monitor-stream__img"
          src={`data:image/jpeg;base64,${frame}`}
          alt="stream"
        />
      ) : (
        <div className="monitor-stream__placeholder">
          {active && connected
            ? <Loader className="monitor-stream__placeholder-icon monitor-stream__placeholder-icon--spin" size={32} />
            : <VideoOff className="monitor-stream__placeholder-icon" size={32} />
          }
          <span className="monitor-stream__placeholder-text">
            {active && connected ? "프레임 수신 중..." : "연결 대기 중"}
          </span>
        </div>
      )}

      {mode === "thumb" && (
        <div className="monitor-stream__thumb-label">{cameraName}</div>
      )}

      {mode === "main" && active && frame && (
        <div className="monitor-stream__fps-badge">{fps} FPS</div>
      )}
    </div>
  );
}
