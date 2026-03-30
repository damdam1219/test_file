import { Users } from "lucide-react";
import "./WorkerPanel.css";

interface Props {
  personCount: number;
}

export default function WorkerPanel({ personCount }: Props) {
  return (
    <div className="monitor-worker">
      <div className="monitor-worker__header">
        <Users size={14} className="monitor-worker__icon" />
        <span className="monitor-worker__title">감지된 작업자 ({personCount})</span>
      </div>
      <div className="monitor-worker__body">
        {personCount === 0 ? (
          <p className="monitor-worker__empty">감지된 작업자 없음</p>
        ) : (
          <p className="monitor-worker__empty">작업자 데이터 수신 중...</p>
        )}
      </div>
    </div>
  );
}
