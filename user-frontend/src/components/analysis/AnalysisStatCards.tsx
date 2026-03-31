import { Thermometer, Wind, AlertTriangle, TrendingUp, Activity, Users } from "lucide-react";
import type { AnalysisStats, EnvironmentData } from "./types";
import { getRebaColor, COLORS } from "./types";

interface Props {
  stats: AnalysisStats;
  environment: EnvironmentData;
}

export default function AnalysisStatCards({ stats, environment }: Props) {
  return (
    <div className="analysis-stat-cards">
      <div className="analysis-stat-card">
        <div className="analysis-stat-card__label">
          <Thermometer size={14} /> 온/습도 평균
        </div>
        <div className="analysis-stat-card__value analysis-stat-card__value--small">
          {environment.avg_temperature.toFixed(1)}°C / {environment.avg_humidity.toFixed(1)}%
        </div>
      </div>

      <div className="analysis-stat-card">
        <div className="analysis-stat-card__label">
          <Wind size={14} /> 가스 유출 수치
        </div>
        <div
          className="analysis-stat-card__value"
          style={{ color: environment.avg_gas > 50 ? COLORS.danger : COLORS.safe }}
        >
          {environment.avg_gas.toFixed(1)} <span className="analysis-stat-card__unit">ppm</span>
        </div>
      </div>

      <div className="analysis-stat-card">
        <div className="analysis-stat-card__label">
          <AlertTriangle size={14} /> 위험 자세 건수
        </div>
        <div className="analysis-stat-card__value" style={{ color: COLORS.danger }}>
          {stats.danger_count}
        </div>
      </div>

      <div className="analysis-stat-card">
        <div className="analysis-stat-card__label">
          <TrendingUp size={14} /> 위험 행동 건수
        </div>
        <div className="analysis-stat-card__value" style={{ color: COLORS.warning }}>
          {stats.alert_count}
        </div>
      </div>

      <div className="analysis-stat-card">
        <div className="analysis-stat-card__label">
          <Activity size={14} /> 평균 피로도
        </div>
        <div
          className="analysis-stat-card__value"
          style={{ color: stats.avg_fatigue >= 80 ? COLORS.danger : stats.avg_fatigue >= 60 ? COLORS.warning : "#fff" }}
        >
          {stats.avg_fatigue.toFixed(1)}<span className="analysis-stat-card__unit">%</span>
        </div>
      </div>

      <div className="analysis-stat-card">
        <div className="analysis-stat-card__label">
          <Users size={14} /> 평균 REBA 점수
        </div>
        <div className="analysis-stat-card__value" style={{ color: getRebaColor(stats.avg_reba) }}>
          {stats.avg_reba.toFixed(1)}
        </div>
      </div>
    </div>
  );
}
