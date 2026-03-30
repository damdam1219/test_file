import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AppLayout from "./components/layout/AppLayout";
import MonitorPage from "./pages/MonitorPage";
import DashboardPage from "./pages/DashboardPage";
import UserSettingsPage from "./pages/UserSettingsPage";
import DeviceSettingsPage from "./pages/DeviceSettingsPage";
import SoftwareUpdatePage from "./pages/SoftwareUpdatePage";

export default function App() {
  return (
    <BrowserRouter>
      <AppLayout>
        <Routes>
          <Route path="/" element={<Navigate to="/monitor" replace />} />
          <Route path="/monitor" element={<MonitorPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/settings/user" element={<UserSettingsPage />} />
          <Route path="/settings/device" element={<DeviceSettingsPage />} />
          <Route path="/settings/update" element={<SoftwareUpdatePage />} />
        </Routes>
      </AppLayout>
    </BrowserRouter>
  );
}
