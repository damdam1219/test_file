import { AlertTriangle } from "lucide-react";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from "recharts";
import type { DangerTypeItem } from "./types";

interface Props {
  data: Record<string, DangerTypeItem[]>;
  zones: string[];
  selectedZone: string;
  onZoneChange: (zone: string) => void;
}

function ChartTooltip({ active, payload }: { active?: boolean; payload?: { name: string; value: number }[] }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="analysis-chart-tooltip">
      <span>{payload[0].name}: <strong>{payload[0].value}건</strong></span>
    </div>
  );
}

export default function AnalysisDangerChart({ data, zones, selectedZone, onZoneChange }: Props) {
  const current = data[selectedZone] ?? [];

  return (
    <div className="analysis-panel">
      <div className="analysis-panel__title">
        <AlertTriangle size={16} />
        구역별 위험 행동 분포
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
        <>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie
                data={current}
                dataKey="count"
                nameKey="type"
                cx="50%"
                cy="50%"
                outerRadius={100}
                label={({ type, percent }) => `${type} (${(percent * 100).toFixed(1)}%)`}
                labelLine={{ stroke: "#555", strokeWidth: 1 }}
              >
                {current.map((entry, i) => (
                  <Cell key={i} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip content={<ChartTooltip />} />
            </PieChart>
          </ResponsiveContainer>
          <div className="analysis-pie-legend">
            {current.map((entry, i) => (
              <div key={i} className="analysis-pie-legend__item">
                <span className="analysis-pie-legend__dot" style={{ background: entry.color }} />
                <span>{entry.type}: <strong>{entry.count}건</strong></span>
              </div>
            ))}
          </div>
        </>
      ) : (
        <p className="analysis-empty">데이터가 없습니다</p>
      )}
    </div>
  );
}
