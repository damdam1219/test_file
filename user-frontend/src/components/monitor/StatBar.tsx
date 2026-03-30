import { Users, AlertTriangle, Activity } from "lucide-react";
import "./StatBar.css";

interface Props {
  totalWorkers: number;
  riskZoneCount: number;
  avgReba: number;
}

export default function StatBar({ totalWorkers, riskZoneCount, avgReba }: Props) {
  return (
    <div className="monitor-statbar">
      <div className="monitor-statbar__item">
        <span className="monitor-statbar__label">
          <Users size={11} /> 총 작업자수
        </span>
        <span className="monitor-statbar__value">{totalWorkers}</span>
      </div>
      <div className="monitor-statbar__divider" />
      <div className="monitor-statbar__item">
        <span className="monitor-statbar__label">
          <AlertTriangle size={11} /> 위험 구역
        </span>
        <span className="monitor-statbar__value monitor-statbar__value--danger">{riskZoneCount}</span>
      </div>
      <div className="monitor-statbar__divider" />
      <div className="monitor-statbar__item">
        <span className="monitor-statbar__label">
          <Activity size={11} /> 평균 피로도
        </span>
        <span className="monitor-statbar__value monitor-statbar__value--warn">{avgReba}%</span>
      </div>
    </div>
  );
}
