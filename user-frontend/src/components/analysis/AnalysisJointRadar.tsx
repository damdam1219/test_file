import { Activity } from "lucide-react";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
  PolarRadiusAxis, Legend, Tooltip, ResponsiveContainer,
} from "recharts";
import type { JointUsageItem } from "./types";
import { COLORS } from "./types";

interface Props {
  joints: JointUsageItem[];
}

function ChartTooltip({ active, payload, label }: { active?: boolean; payload?: { name: string; value: number; color: string }[]; label?: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="analysis-chart-tooltip">
      <div className="analysis-chart-tooltip__label">{label}</div>
      {payload.map((entry, i) => (
        <div key={i} style={{ color: entry.color }}>
          {entry.name}: <strong>{entry.value.toFixed(1)}%</strong>
        </div>
      ))}
    </div>
  );
}

export default function AnalysisJointRadar({ joints }: Props) {
  const chartData = joints.map(j => ({
    joint:   j.label,
    usage:   j.usage_ratio,
    fatigue: j.avg_fatigue,
  }));

  return (
    <div className="analysis-panel">
      <div className="analysis-panel__title">
        <Activity size={16} />
        관절별 부하 레이더
      </div>
      {joints.length > 0 ? (
        <ResponsiveContainer width="100%" height={300}>
          <RadarChart data={chartData}>
            <PolarGrid stroke="#2a2a2a" />
            <PolarAngleAxis dataKey="joint" stroke="#777" tick={{ fontSize: 12 }} />
            <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#444" tick={{ fontSize: 10 }} />
            <Radar name="부하율 (%)" dataKey="usage"   stroke={COLORS.primary} fill={COLORS.primary} fillOpacity={0.3} />
            <Radar name="피로도 (%)" dataKey="fatigue" stroke={COLORS.danger}  fill={COLORS.danger}  fillOpacity={0.2} />
            <Legend wrapperStyle={{ fontSize: 13 }} />
            <Tooltip content={<ChartTooltip />} />
          </RadarChart>
        </ResponsiveContainer>
      ) : (
        <p className="analysis-empty">데이터가 없습니다</p>
      )}
    </div>
  );
}
