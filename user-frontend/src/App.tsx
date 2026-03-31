import { useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AppLayout from "./components/layout/AppLayout";
import MonitorPage from "./pages/MonitorPage";
import AnalysisPage from "./pages/AnalysisPage";
import UserSettingsPage from "./pages/UserSettingsPage";
import DeviceSettingsPage from "./pages/DeviceSettingsPage";
import SoftwareUpdatePage from "./pages/SoftwareUpdatePage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";

export default function App() {
  const [user, setUser] = useState<object | null>(() => {
    const stored = sessionStorage.getItem("user");
    return stored ? JSON.parse(stored) : null;
  });

  const handleLoginSuccess = (userData: object) => {
    setUser(userData);
  };

  const handleLogout = () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("user");
    setUser(null);
  };

  return (
    <BrowserRouter>
      <Routes>
        {/* 인증 불필요 라우트 */}
        <Route path="/login" element={user ? <Navigate to="/monitor" replace /> : <LoginPage onLoginSuccess={handleLoginSuccess} />} />
        <Route path="/register" element={user ? <Navigate to="/monitor" replace /> : <RegisterPage />} />

        {/* 인증 필요 라우트 */}
        <Route
          path="/*"
          element={
            user ? (
              <AppLayout onLogout={handleLogout}>
                <Routes>
                  <Route path="/" element={<Navigate to="/monitor" replace />} />
                  <Route path="/monitor" element={<MonitorPage />} />
                  <Route path="/dashboard" element={<AnalysisPage />} />
                  <Route path="/settings/user" element={<UserSettingsPage />} />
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
    </BrowserRouter>
  );
}
