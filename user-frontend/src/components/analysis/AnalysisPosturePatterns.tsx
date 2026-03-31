import { GitBranch } from "lucide-react";
import type { PosturePattern } from "./types";
import { BODY_PART_COLORS, getRebaColor } from "./types";

interface Props {
  patterns: PosturePattern[];
}

export default function AnalysisPosturePatterns({ patterns }: Props) {
  return (
    <div className="analysis-panel">
      <div className="analysis-panel__title">
        <GitBranch size={16} />
        위험 자세 패턴 TOP 5
      </div>
      {patterns.length > 0 ? (
        <ul className="analysis-pattern-list">
          {patterns.map((p, i) => (
            <li key={i} className="analysis-pattern-item">
              <span className="analysis-pattern-item__rank">{i + 1}</span>
              <div className="analysis-pattern-item__tags">
                {p.joints.map((joint, ji) => (
                  <span
                    key={ji}
                    className="analysis-joint-tag"
                    style={{
                      background: `${BODY_PART_COLORS[p.joints_keys[ji]] ?? "#8CABD4"}28`,
                      color: BODY_PART_COLORS[p.joints_keys[ji]] ?? "#8CABD4",
                    }}
                  >
                    {joint}
                  </span>
                ))}
              </div>
              <div className="analysis-pattern-item__stats">
                <span className="analysis-pattern-item__reba" style={{ color: getRebaColor(p.avg_reba) }}>
                  REBA {p.avg_reba}
                </span>
                <span className="analysis-pattern-item__count">
                  {p.count}건 ({p.ratio}%)
                </span>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="analysis-empty">데이터가 없습니다</p>
      )}
    </div>
  );
}
