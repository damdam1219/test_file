import { Users, ChevronDown, ChevronUp, Activity, RefreshCw } from "lucide-react";
import type {
  WorkerSummary,
  WorkerFatigue,
  WorkerRepetition,
} from "../../hooks/useWebSocket";
import "./WorkerPanel.css";

interface Props {
  workers: WorkerSummary[];
  fatigueMap: Record<number, WorkerFatigue>;
  repetitionMap: Record<number, WorkerRepetition>;
  selectedWorkerId?: number | null;
  onWorkerSelect?: (trackId: number | null) => void;
}

const RISK_LABEL: Record<string, string> = {
  LOW:       "안전",
  MEDIUM:    "주의",
  HIGH:      "위험",
  VERY_HIGH: "매우위험",
};

const BODY_PART_ORDER = ["neck", "trunk", "legs", "upper_arm", "lower_arm", "wrist"];
const BODY_PART_LABEL: Record<string, string> = {
  neck:      "목",
  trunk:     "몸통",
  legs:      "다리",
  upper_arm: "상완",
  lower_arm: "전완",
  wrist:     "손목",
};

const WORKER_COLORS = [
  "#3B82F6", "#7C3AED", "#06B6D4", "#10B981",
  "#F59E0B", "#EC4899", "#6366F1", "#14B8A6",
];

function getWorkerColor(trackId: number): string {
  return WORKER_COLORS[(trackId - 1) % WORKER_COLORS.length];
}

function getRiskClass(level: WorkerSummary["risk_level"]): string {
  if (level === "HIGH" || level === "VERY_HIGH") return "worker-id-badge--high";
  if (level === "MEDIUM") return "worker-id-badge--medium";
  return "worker-id-badge--low";
}

function fatigueColor(v: number): string {
  if (v >= 85) return "#FF4757";
  if (v >= 60) return "#FFA502";
  if (v >= 30) return "#FECA57";
  return "#2ED573";
}

export default function WorkerPanel({ workers, fatigueMap, repetitionMap, selectedWorkerId = null, onWorkerSelect }: Props) {
  const handleRowClick = (trackId: number) => {
    onWorkerSelect?.(selectedWorkerId === trackId ? null : trackId);
  };

  return (
    <div className="monitor-worker">
      <div className="monitor-worker__header">
        <Users size={16} className="monitor-worker__icon" />
        <span className="monitor-worker__title">감지된 작업자 ({workers.length})</span>
      </div>

      <div className="monitor-worker__body">
        {workers.length === 0 ? (
          <p className="monitor-worker__empty">감지된 작업자 없음</p>
        ) : (
          <ul className="monitor-worker__list">
            {workers.map(worker => {
              const fatigue = fatigueMap[worker.track_id];
              const repetition = repetitionMap[worker.track_id];
              const isSelected = selectedWorkerId === worker.track_id;
              const color = getWorkerColor(worker.track_id);
              const overallFatigue = fatigue?.overall_fatigue ?? 0;

              return (
                <li key={worker.track_id} className="monitor-worker__item">
                  {/* 행 */}
                  <button
                    className={`worker-row${isSelected ? " worker-row--active" : ""}`}
                    onClick={() => handleRowClick(worker.track_id)}
                  >
                    {/* 원형 ID 배지 */}
                    <div
                      className={`worker-id-badge ${getRiskClass(worker.risk_level)}`}
                      style={{ background: `color-mix(in srgb, ${color} 20%, transparent)`, color }}
                    >
                      {worker.track_id}
                    </div>

                    {/* 이름 + 메타 */}
                    <div className="worker-row__info">
                      <span className="worker-row__name">작업자 #{worker.track_id}</span>
                      <span className="worker-row__meta">
                        {worker.reba_score !== null ? `REBA ${worker.reba_score}` : "REBA -"}
                        {worker.risk_level && (
                          <span className="worker-row__risk-label">
                            &nbsp;·&nbsp;{RISK_LABEL[worker.risk_level]}
                          </span>
                        )}
                      </span>
                    </div>

                    {/* 우측 피로도 */}
                    <div className="worker-row__fatigue-col">
                      <span
                        className="worker-row__fatigue-pct"
                        style={{ color: fatigueColor(overallFatigue) }}
                      >
                        {overallFatigue.toFixed(0)}%
                      </span>
                      <div className="worker-row__fatigue-bar-bg">
                        <div
                          className="worker-row__fatigue-bar-fill"
                          style={{
                            width: `${Math.min(overallFatigue, 100)}%`,
                            background: fatigueColor(overallFatigue),
                          }}
                        />
                      </div>
                    </div>

                    <span className="worker-row__chevron">
                      {isSelected ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                    </span>
                  </button>

                  {/* 상세 카드 */}
                  {isSelected && (
                    <div className="worker-detail" style={{ borderLeft: `3px solid ${color}` }}>
                      <div className="worker-detail__row">
                        <span className="worker-detail__label">위험 등급</span>
                        <span className="worker-detail__value">
                          {worker.risk_level ? RISK_LABEL[worker.risk_level] : "-"}
                        </span>
                      </div>
                      <div className="worker-detail__row">
                        <span className="worker-detail__label">REBA 점수</span>
                        <span className="worker-detail__value">
                          {worker.reba_score !== null ? worker.reba_score : "-"}
                        </span>
                      </div>
                      <div className="worker-detail__row">
                        <span className="worker-detail__label">종합 피로도</span>
                        <span
                          className="worker-detail__value"
                          style={{ color: fatigueColor(overallFatigue) }}
                        >
                          {fatigue ? `${fatigue.overall_fatigue.toFixed(1)}%` : "데이터 없음"}
                        </span>
                      </div>

                      {fatigue?.body_parts && (
                        <div className="worker-detail__body-parts">
                          <div className="worker-detail__section-title">
                            <Activity size={11} /> 부위별 피로도
                          </div>
                          {BODY_PART_ORDER.map(key => {
                            const part = fatigue.body_parts[key];
                            if (!part) return null;
                            const c = fatigueColor(part.fatigue);
                            return (
                              <div key={key} className="fatigue-bar">
                                <span className="fatigue-bar__label">
                                  {BODY_PART_LABEL[key] ?? key}
                                </span>
                                <div className="fatigue-bar__track">
                                  <div
                                    className="fatigue-bar__fill"
                                    style={{
                                      width: `${Math.min(part.fatigue, 100)}%`,
                                      background: c,
                                    }}
                                  />
                                </div>
                                <span className="fatigue-bar__pct" style={{ color: c }}>
                                  {part.fatigue.toFixed(0)}%
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      )}

                      {repetition && repetition.repetition_count > 0 && (
                        <div
                          className="worker-detail__repetition"
                          style={{
                            background: repetition.repetition_count >= 10
                              ? "rgba(255,71,87,0.2)"
                              : repetition.repetition_count >= 5
                              ? "rgba(255,165,2,0.2)"
                              : "rgba(46,213,115,0.12)",
                            color: repetition.repetition_count >= 10 ? "#FF4757"
                              : repetition.repetition_count >= 5 ? "#FFA502" : "#2ED573",
                          }}
                        >
                          <RefreshCw size={11} />
                          &nbsp;반복동작 {repetition.repetition_count}회 감지
                          {repetition.repetition_type_name && (
                            <span className="worker-detail__repetition-type">
                              &nbsp;({repetition.repetition_type_name})
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}
