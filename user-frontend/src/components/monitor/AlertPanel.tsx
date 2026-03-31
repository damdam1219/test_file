import { useState } from "react";
import { Bell, Activity, RefreshCw, AlertTriangle, Clock, Eye, X, Users, AlertOctagon } from "lucide-react";
import "./AlertPanel.css";

interface AlertItem {
  id: string;
  track_id: number;
  level: "warning" | "danger";
  type: "fatigue" | "repetition" | "reba";
  message: string;
  timestamp: number;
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

function formatFullTime(timestamp: number): string {
  return new Date(timestamp).toLocaleString("ko-KR", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

const TYPE_ICON: Record<AlertItem["type"], JSX.Element> = {
  fatigue:    <Activity size={13} />,
  repetition: <RefreshCw size={13} />,
  reba:       <AlertTriangle size={13} />,
};

const TYPE_LABEL: Record<AlertItem["type"], string> = {
  fatigue:    "피로도",
  repetition: "반복동작",
  reba:       "자세위험",
};

const TYPE_DESC: Record<AlertItem["type"], string> = {
  fatigue:    "작업자의 신체 누적 피로도가 임계값을 초과했습니다. 즉시 휴식을 취하도록 조치하세요.",
  repetition: "동일한 동작이 반복적으로 감지되었습니다. 작업 방식 변경이나 교대 조치가 필요합니다.",
  reba:       "REBA 평가 결과 위험한 자세가 감지되었습니다. 즉각적인 자세 교정이 필요합니다.",
};

// ── 상황확인 모달 ────────────────────────────────────────────────────
function AlertModal({ alert, onClose, onDismiss }: {
  alert: AlertItem;
  onClose: () => void;
  onDismiss: (id: string) => void;
}) {
  const handleConfirm = () => {
    onDismiss(alert.id);
    onClose();
  };

  return (
    <div className="alert-modal-overlay" onClick={onClose}>
      <div className="alert-modal" onClick={e => e.stopPropagation()}>
        {/* 헤더 */}
        <div className={`alert-modal__header alert-modal__header--${alert.level}`}>
          <div className="alert-modal__header-left">
            <AlertOctagon size={18} />
            <span className="alert-modal__title">위험 상황 상세 정보</span>
          </div>
          <button className="alert-modal__close" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        {/* 본문 */}
        <div className="alert-modal__body">
          {/* 알림 레벨 뱃지 */}
          <div className="alert-modal__level-row">
            <span className={`alert-modal__level-badge alert-modal__level-badge--${alert.level}`}>
              {TYPE_ICON[alert.type]}
              {alert.level === "danger" ? "위험" : "주의"} · {TYPE_LABEL[alert.type]}
            </span>
          </div>

          {/* 메시지 */}
          <p className="alert-modal__message">{alert.message}</p>

          {/* 설명 */}
          <p className="alert-modal__desc">{TYPE_DESC[alert.type]}</p>

          {/* 정보 그리드 */}
          <div className="alert-modal__info-grid">
            <div className="alert-modal__info-row">
              <span className="alert-modal__info-label">
                <Clock size={13} /> 발생 시간
              </span>
              <span className="alert-modal__info-value">{formatFullTime(alert.timestamp)}</span>
            </div>
            <div className="alert-modal__info-row">
              <span className="alert-modal__info-label">
                <Users size={13} /> 작업자 ID
              </span>
              <span className="alert-modal__info-value">#{alert.track_id}</span>
            </div>
            <div className="alert-modal__info-row">
              <span className="alert-modal__info-label">
                <AlertTriangle size={13} /> 알림 유형
              </span>
              <span className="alert-modal__info-value">{TYPE_LABEL[alert.type]}</span>
            </div>
          </div>
        </div>

        {/* 푸터 */}
        <div className="alert-modal__footer">
          <button className="alert-modal__btn alert-modal__btn--cancel" onClick={onClose}>
            닫기
          </button>
          <button className="alert-modal__btn alert-modal__btn--confirm" onClick={handleConfirm}>
            확인 완료 (알림 삭제)
          </button>
        </div>
      </div>
    </div>
  );
}

// ── AlertPanel 본체 ──────────────────────────────────────────────────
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

      {/* 모달 */}
      {selectedAlert && (
        <AlertModal
          alert={selectedAlert}
          onClose={() => setSelectedAlert(null)}
          onDismiss={onDismiss}
        />
      )}
    </>
  );
}
