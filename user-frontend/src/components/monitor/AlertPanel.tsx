import { useState } from "react";
import type { ReactElement } from "react";
import { Bell, Activity, RefreshCw, AlertTriangle, Clock, Eye } from "lucide-react";
import AlertDetailModal from "../analysis/AlertDetailModal";
import type { AnalysisAlert } from "../analysis/types";
import "./AlertPanel.css";

interface AlertItem {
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

interface Props {
  alerts: AlertItem[];
  onDismiss: (id: string) => void;
}

function formatTime(timestamp: number): string {
  return new Date(timestamp).toLocaleTimeString("ko-KR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

const TYPE_ICON: Record<AlertItem["type"], ReactElement> = {
  fatigue:    <Activity size={13} />,
  repetition: <RefreshCw size={13} />,
  reba:       <AlertTriangle size={13} />,
};

const TYPE_LABEL: Record<AlertItem["type"], string> = {
  fatigue:    "피로도",
  repetition: "반복동작",
  reba:       "자세위험",
};

/** AlertItem → AlertDetailModal이 요구하는 AnalysisAlert 형태로 변환 */
function toAnalysisAlert(a: AlertItem): AnalysisAlert {
  return {
    id:           parseInt(a.id) || 0,
    type:         a.level,          // "danger" | "warning"
    alert_type:   a.type,           // "fatigue" | "repetition" | "reba"
    message:      a.message,
    timestamp:    new Date(a.timestamp).toISOString(),
    camera_id:    a.camera_id ?? 0,
    camera_name:  a.camera_name,
    camera_zone:  a.camera_zone,
    track_id:     a.track_id,
    has_snapshot: false,
  };
}

export default function AlertPanel({ alerts, onDismiss }: Props) {
  const [selectedAlert, setSelectedAlert] = useState<AlertItem | null>(null);

  const sorted = [...alerts].sort((a, b) => b.timestamp - a.timestamp);

  return (
    <>
      <div className="monitor-alert">
        <div className="monitor-alert__header">
          <Bell size={16} className="monitor-alert__icon" />
          <span className="monitor-alert__title">실시간 알림</span>
          {alerts.length > 0 && (
            <span className="monitor-alert__count">{alerts.length}</span>
          )}
        </div>

        <div className="monitor-alert__body">
          {sorted.length === 0 ? (
            <p className="monitor-alert__empty">새로운 알림이 없습니다</p>
          ) : (
            <ul className="monitor-alert__list">
              {sorted.map(alert => (
                <li key={alert.id} className={`alert-card alert-card--${alert.level}`}>
                  <div className="alert-card__time">
                    <Clock size={11} />
                    {formatTime(alert.timestamp)}
                  </div>
                  <div className="alert-card__header">
                    <span className="alert-card__message">{alert.message}</span>
                    <span className={`alert-card__badge alert-card__badge--${alert.level}`}>
                      {TYPE_ICON[alert.type]}
                      {TYPE_LABEL[alert.type]}
                    </span>
                  </div>
                  <button
                    className="alert-card__btn"
                    onClick={() => setSelectedAlert(alert)}
                  >
                    <Eye size={12} />
                    상황 확인
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {selectedAlert && (
        <AlertDetailModal
          alert={toAnalysisAlert(selectedAlert)}
          onClose={() => setSelectedAlert(null)}
          onDismiss={() => onDismiss(selectedAlert.id)}
        />
      )}
    </>
  );
}
