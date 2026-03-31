import { Users, AlertTriangle, Activity } from "lucide-react";
import "./StatBar.css";

interface Props {
  totalWorkers: number;
  riskZoneCount: number;
  avgFatigue: number;
}

export default function StatBar({ totalWorkers, riskZoneCount, avgFatigue }: Props) {
  const fatigueColor =
    avgFatigue >= 80 ? "#FF4757" :
    avgFatigue >= 60 ? "#FFA502" : "#fff";

  return (
    <div className="monitor-statbar">
      <div className="monitor-statbar__card">
        <div className="monitor-statbar__label">
          <Users size={12} /> 총 작업자수
        </div>
        <div className="monitor-statbar__value">{totalWorkers}</div>
      </div>
      <div className="monitor-statbar__divider" />
      <div className="monitor-statbar__card">
        <div className="monitor-statbar__label">
          <AlertTriangle size={12} /> 위험 구역
        </div>
        <div className="monitor-statbar__value monitor-statbar__value--danger">{riskZoneCount}</div>
      </div>
      <div className="monitor-statbar__divider" />
      <div className="monitor-statbar__card">
        <div className="monitor-statbar__label">
          <Activity size={12} /> 평균 피로도
        </div>
        <div className="monitor-statbar__value" style={{ color: fatigueColor }}>
          {avgFatigue.toFixed(1)}%
        </div>
      </div>
    </div>
  );
}
