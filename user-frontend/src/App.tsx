import { useCallback } from "react";
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "./hooks/useAuth";
import AppLayout from "./components/layout/AppLayout";
import MonitorPage from "./pages/MonitorPage";
import AnalysisPage from "./pages/AnalysisPage";
import UserSettingsPage from "./pages/UserSettingsPage";
import DeviceSettingsPage from "./pages/DeviceSettingsPage";
import SoftwareUpdatePage from "./pages/SoftwareUpdatePage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";

// ── BrowserRouter 안에서 실행되어야 useNavigate 사용 가능 ──────────
function AppRoutes() {
  const navigate = useNavigate();

  const { user, loading, login, logout } = useAuth(
    // 토큰 만료 / 로그아웃 시 로그인 페이지로 이동
    useCallback(() => navigate("/login", { replace: true }), [navigate]),
  );

  const handleLoginSuccess = useCallback(async (userid: string, password: string) => {
    await login({ userid, password });
  }, [login]);

  if (loading) {
    return (
      <div style={{
        minHeight: "100vh", background: "#0f0f0f",
        display: "flex", alignItems: "center", justifyContent: "center",
        color: "#666", fontSize: "0.85rem",
      }}>
        로딩 중...
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login"    element={user ? <Navigate to="/monitor" replace /> : <LoginPage    onLoginSuccess={handleLoginSuccess} />} />
      <Route path="/register" element={user ? <Navigate to="/monitor" replace /> : <RegisterPage />} />

      <Route
        path="/*"
        element={
          user ? (
            <AppLayout onLogout={logout} displayName={user.username ?? user.userid}>
              <Routes>
                <Route path="/"                element={<Navigate to="/monitor" replace />} />
                <Route path="/monitor"         element={<MonitorPage />} />
                <Route path="/dashboard"       element={<AnalysisPage />} />
                <Route path="/settings/user"   element={<UserSettingsPage />} />
                <Route path="/settings/device" element={<DeviceSettingsPage />} />
                <Route path="/settings/update" element={<SoftwareUpdatePage />} />
              </Routes>
            </AppLayout>
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
