import { Bell } from "lucide-react";
import "./AlertPanel.css";

export default function AlertPanel() {
  return (
    <div className="monitor-alert">
      <div className="monitor-alert__header">
        <Bell size={14} className="monitor-alert__icon" />
        <span className="monitor-alert__title">실시간 알림</span>
      </div>
      <div className="monitor-alert__body">
        <p className="monitor-alert__empty">새로운 알림이 없습니다</p>
      </div>
    </div>
  );
}
