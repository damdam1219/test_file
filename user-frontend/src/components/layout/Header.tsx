import { useState, useEffect } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { Video, BarChart2, User, LogOut, Cpu, Download, Users } from "lucide-react";
import "./Header.css";

interface Props {
  onLogout?: () => void;
  variant?: "app" | "auth"; // app: 로그인 후, auth: 로그인 전
  displayName?: string;
}

export default function Header({ onLogout, variant = "app", displayName = "사용자" }: Props) {
  const navigate = useNavigate();
  const location = useLocation();
  const [time, setTime] = useState(new Date());
  const [dropdownOpen, setDropdownOpen] = useState(false);

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const formatDate = (d: Date) =>
    `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, "0")}.${String(d.getDate()).padStart(2, "0")}.`;

  const formatTime = (d: Date) =>
    `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:${String(d.getSeconds()).padStart(2, "0")}`;

  return (
    <header className="header">
      <div className="header__logo" onClick={() => navigate("/monitor")}>
        <img src="/logo.png" alt="logo" className="header__logo-img" />
        <div className="header__logo-text">
          <span className="header__logo-title">AI INDUSTRIAL SAFETY SYSTEM</span>
          <span className="header__logo-sub">Smart Factory Real-time Monitoring</span>
        </div>
      </div>

      {variant === "app" && (
        <nav className="header__nav">
          <button
            className={`header__nav-btn ${location.pathname.startsWith("/monitor") ? "header__nav-btn--active" : ""}`}
            onClick={() => navigate("/monitor")}
          >
            <Video size={14} /> 모니터링
          </button>
          <button
            className={`header__nav-btn ${location.pathname.startsWith("/dashboard") ? "header__nav-btn--active" : ""}`}
            onClick={() => navigate("/dashboard")}
          >
            <BarChart2 size={14} /> 분석
          </button>
        </nav>
      )}

      {variant === "app" && (
        <div className="header__right">
          <div className="header__clock">
            <span className="header__clock-date">{formatDate(time)}</span>
            <span className="header__clock-time">{formatTime(time)}</span>
          </div>

          <div className={`header__user ${dropdownOpen ? "header__user--active" : ""}`} onClick={() => setDropdownOpen(v => !v)}>
            <User size={15} />
            <span className="header__user-name">{displayName}</span>

            {dropdownOpen && (
              <div className="header__dropdown">
                <button className="header__dropdown-item" onClick={() => navigate("/settings/device")}>
                  <Cpu size={14} /> 장치 설정
                </button>
                <button className="header__dropdown-item" onClick={() => navigate("/settings/update")}>
                  <Download size={14} /> 소프트웨어 업데이트
                </button>
                <button className="header__dropdown-item" onClick={() => navigate("/settings/user")}>
                  <Users size={14} /> 사용자 설정
                </button>
                <hr className="header__dropdown-divider" />
                <button className="header__dropdown-item header__dropdown-item--logout" onClick={onLogout}>
                  <LogOut size={14} /> 로그아웃
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
