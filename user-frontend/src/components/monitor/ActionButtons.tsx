import { Radio, Volume2, Move } from "lucide-react";
import "./ActionButtons.css";

export default function ActionButtons() {
  return (
    <div className="monitor-actions">
      <button className="monitor-actions__btn monitor-actions__btn--broadcast">
        <Radio size={15} /> 사내 방송
      </button>
      <button className="monitor-actions__btn monitor-actions__btn--alarm">
        <Volume2 size={15} /> 경고음 알람
      </button>
    </div>
  );
}
