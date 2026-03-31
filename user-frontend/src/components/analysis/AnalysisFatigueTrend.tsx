import { Clock } from "lucide-react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from "recharts";
import type { FatigueTrendPoint } from "./types";
import { COLORS } from "./types";

interface Props {
  data: Record<string, FatigueTrendPoint[]>;
  zones: string[];
  selectedZone: string;
  onZoneChange: (zone: string) => void;
}

function ChartTooltip({ active, payload, label }: { active?: boolean; payload?: { name: string; value: number }[]; label?: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="analysis-chart-tooltip">
      <div className="analysis-chart-tooltip__label">{label}</div>
      <div style={{ color: COLORS.primary }}>
        {payload[0].name}: <strong>{payload[0].value.toFixed(1)}%</strong>
      </div>
    </div>
  );
}

export default function AnalysisFatigueTrend({ data, zones, selectedZone, onZoneChange }: Props) {
  const current = data[selectedZone] ?? [];

  return (
    <div className="analysis-panel">
      <div className="analysis-panel__title">
        <Clock size={16} />
        시간대별 피로도 점수
      </div>
      <div className="analysis-zone-toggle">
        {zones.map(zone => (
          <button
            key={zone}
            className={`analysis-zone-btn${selectedZone === zone ? " analysis-zone-btn--active" : ""}`}
            onClick={() => onZoneChange(zone)}
          >
            {zone}
          </button>
        ))}
      </div>
      {current.length > 0 ? (
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={current}>
            <defs>
              <linearGradient id="fatigueGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%"  stopColor={COLORS.primary} stopOpacity={0.7} />
                <stop offset="95%" stopColor={COLORS.primary} stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#2a2a2a" />
            <XAxis dataKey="time" stroke="#555" tick={{ fontSize: 11 }} />
            <YAxis stroke="#555" tick={{ fontSize: 11 }} domain={[0, 100]}
              label={{ value: "피로도 (%)", angle: -90, position: "insideLeft", style: { fill: "#555", fontSize: 11 } }}
            />
            <Tooltip content={<ChartTooltip />} />
            <Area
              type="monotone"
              dataKey="fatigue"
              name={`${selectedZone === "전체" ? "전체" : `구역 ${selectedZone}`} 피로도`}
              stroke={COLORS.primary}
              strokeWidth={2}
              fill="url(#fatigueGradient)"
              dot={{ r: 3, fill: COLORS.primary }}
            />
          </AreaChart>
        </ResponsiveContainer>
      ) : (
        <p className="analysis-empty">데이터가 없습니다</p>
      )}
    </div>
  );
}
