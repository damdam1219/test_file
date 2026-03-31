import { useState } from "react";
import { Bell, Eye, X, Clock, Users, Activity, AlertTriangle, Video } from "lucide-react";
import type { AnalysisAlert } from "./types";

interface Props {
  alerts: AnalysisAlert[];
}

function getRiskColor(level: AnalysisAlert["risk_level"]): string {
  if (level === "very_high" || level === "high") return "#D96B78";
  if (level === "medium") return "#D4885A";
  return "#5BB89A";
}

function getRiskText(level: AnalysisAlert["risk_level"]): string {
  if (level === "very_high") return "매우 위험";
  if (level === "high")      return "위험";
  if (level === "medium")    return "주의";
  return "안전";
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
}

function AlertDetailModal({ alert, onClose }: { alert: AnalysisAlert; onClose: () => void }) {
  return (
    <div className="analysis-modal-overlay" onClick={onClose}>
      <div className="analysis-modal" onClick={e => e.stopPropagation()}>
        <div className={`analysis-modal__header analysis-modal__header--${alert.type}`}>
          <div className="analysis-modal__header-left">
            <AlertTriangle size={16} />
            <span>위험 상황 상세 정보</span>
          </div>
          <button className="analysis-modal__close" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <div className="analysis-modal__body">
          <div className="analysis-modal__snapshot">
            {alert.snapshot ? (
              <img src={`data:image/jpeg;base64,${alert.snapshot}`} alt="스냅샷" />
            ) : (
              <div className="analysis-modal__snapshot-empty">
                <Video size={40} />
                <span>스냅샷 이미지 없음</span>
              </div>
            )}
          </div>

          <div className="analysis-modal__info-grid">
            <div className="analysis-modal__info-row">
              <span className="analysis-modal__info-label"><Clock size={13} /> 발생 시간</span>
              <span>{new Date(alert.timestamp).toLocaleString("ko-KR")}</span>
            </div>
            <div className="analysis-modal__info-row">
              <span className="analysis-modal__info-label"><Users size={13} /> 작업자 ID</span>
              <span>#{alert.worker_id}</span>
            </div>
            <div className="analysis-modal__info-row">
              <span className="analysis-modal__info-label"><Video size={13} /> 카메라</span>
              <span>{alert.camera_id} — 구역 {alert.zone}</span>
            </div>
          </div>

          <div className="analysis-modal__metrics">
            <div className="analysis-modal__metric">
              <div className="analysis-modal__metric-label"><AlertTriangle size={13} /> 위험 유형</div>
              <div className="analysis-modal__metric-value" style={{ color: alert.type === "danger" ? "#D96B78" : "#D4885A" }}>
                {alert.type === "danger" ? "위험 자세" : "위험 행동"}
              </div>
            </div>
            <div className="analysis-modal__metric">
              <div className="analysis-modal__metric-label"><Activity size={13} /> REBA 점수</div>
              <div className="analysis-modal__metric-value" style={{
                color: (alert.reba_score ?? 0) >= 8 ? "#D96B78" : (alert.reba_score ?? 0) >= 4 ? "#D4885A" : "#5BB89A"
              }}>
                {alert.reba_score ?? "N/A"}
              </div>
            </div>
            <div className="analysis-modal__metric">
              <div className="analysis-modal__metric-label"><AlertTriangle size={13} /> 위험 등급</div>
              <div className="analysis-modal__metric-value" style={{ color: getRiskColor(alert.risk_level) }}>
                {alert.risk_level ? getRiskText(alert.risk_level) : "N/A"}
              </div>
            </div>
          </div>

          <div className="analysis-modal__message">{alert.message}</div>
        </div>

        <div className="analysis-modal__footer">
          <button className="analysis-modal__btn" onClick={onClose}>닫기</button>
          <button className="analysis-modal__btn analysis-modal__btn--primary" onClick={onClose}>확인</button>
        </div>
      </div>
    </div>
  );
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
            {alerts.slice(0, 10).map((alert, i) => (
              <li key={i} className={`analysis-alert-item analysis-alert-item--${alert.type}`}>
                <div className="analysis-alert-item__content">
                  <span className="analysis-alert-item__message">{alert.message}</span>
                  <div className="analysis-alert-item__meta">
                    <span><Clock size={11} /> {formatTime(alert.timestamp)}</span>
                    <span>구역 {alert.zone}</span>
                    <span>작업자 #{alert.worker_id}</span>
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

      {selected && (
        <AlertDetailModal alert={selected} onClose={() => setSelected(null)} />
      )}
    </>
  );
}
