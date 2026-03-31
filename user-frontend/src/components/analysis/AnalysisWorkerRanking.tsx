import { UserCheck } from "lucide-react";
import type { WorkerRankItem } from "./types";
import { BODY_PART_COLORS, getRebaColor, COLORS } from "./types";

interface Props {
  workers: WorkerRankItem[];
}

export default function AnalysisWorkerRanking({ workers }: Props) {
  return (
    <div className="analysis-panel">
      <div className="analysis-panel__title">
        <UserCheck size={16} />
        작업자 위험 랭킹 TOP 10
      </div>
      {workers.length > 0 ? (
        <div className="analysis-table-wrap">
          <table className="analysis-table">
            <thead>
              <tr>
                <th>#</th>
                <th>작업자</th>
                <th>평균 REBA</th>
                <th>위험 횟수</th>
                <th>피로도</th>
                <th>취약 관절</th>
              </tr>
            </thead>
            <tbody>
              {workers.map((w, i) => (
                <tr key={w.worker_id}>
                  <td className="analysis-table__rank">{i + 1}</td>
                  <td className="analysis-table__worker">#{w.worker_id}</td>
                  <td>
                    <span
                      className="analysis-reba-badge"
                      style={{
                        background: `${getRebaColor(w.avg_reba)}28`,
                        color: getRebaColor(w.avg_reba),
                      }}
                    >
                      {w.avg_reba.toFixed(1)}
                    </span>
                  </td>
                  <td style={{ color: w.danger_count > 0 ? COLORS.danger : "#666" }}>
                    {w.danger_count}
                  </td>
                  <td style={{ color: w.avg_fatigue >= 60 ? COLORS.danger : w.avg_fatigue >= 30 ? COLORS.warning : COLORS.safe }}>
                    {w.avg_fatigue.toFixed(1)}%
                  </td>
                  <td>
                    <span
                      className="analysis-joint-tag"
                      style={{
                        background: `${BODY_PART_COLORS[w.weak_joint_key] ?? COLORS.primary}28`,
                        color: BODY_PART_COLORS[w.weak_joint_key] ?? COLORS.primary,
                      }}
                    >
                      {w.weak_joint}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="analysis-empty">데이터가 없습니다</p>
      )}
    </div>
  );
}
