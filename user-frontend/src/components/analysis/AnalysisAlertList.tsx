import { useState } from "react";
import { Bell, Clock, Eye } from "lucide-react";
import AlertDetailModal from "./AlertDetailModal";
import type { AnalysisAlert } from "./types";
import { COLORS } from "./types";

interface Props {
  alerts: AnalysisAlert[];
}

const ALERT_TYPE_LABEL: Record<string, string> = {
  reba:       "자세 위험",
  fatigue:    "피로도",
  repetition: "반복동작",
  danger:     "위험행동",
};

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
}

export default function AnalysisAlertList({ alerts }: Props) {
  const [selected, setSelected] = useState<AnalysisAlert | null>(null);

  return (
    <>
      <div className="analysis-panel">
        <div className="analysis-panel__title">
          <Bell size={16} />
          위험 행동 알림 조회
        </div>
        {alerts.length > 0 ? (
          <ul className="analysis-alert-list">
            {alerts.slice(0, 10).map((alert) => (
              <li key={alert.id} className={`analysis-alert-item analysis-alert-item--${alert.type}`}>
                <div className="analysis-alert-item__content">
                  <div className="analysis-alert-item__header">
                    <span
                      className="analysis-alert-item__badge"
                      style={{ color: alert.type === "danger" ? COLORS.danger : COLORS.warning }}
                    >
                      {ALERT_TYPE_LABEL[alert.alert_type ?? ""] ?? alert.alert_type}
                    </span>
                    <span className="analysis-alert-item__meta">
                      <Clock size={11} /> {formatTime(alert.timestamp)}
                    </span>
                  </div>
                  <span className="analysis-alert-item__message">{alert.message}</span>
                  <div className="analysis-alert-item__meta">
                    {alert.camera_name || alert.camera_zone
                      ? <span>{alert.camera_name}{alert.camera_zone ? ` - ${alert.camera_zone}` : ""}</span>
                      : <span>카메라 #{alert.camera_id}</span>
                    }
                    <span>작업자 #{alert.track_id}</span>
                  </div>
                </div>
                <button className="analysis-alert-item__btn" onClick={() => setSelected(alert)}>
                  <Eye size={13} /> 상황 확인
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="analysis-empty">알림이 없습니다</p>
        )}
      </div>

      {selected && <AlertDetailModal alert={selected} onClose={() => setSelected(null)} />}
    </>
  );
}
