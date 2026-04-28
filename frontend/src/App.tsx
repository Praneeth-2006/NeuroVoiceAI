import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import DashboardLayout from './layouts/DashboardLayout';
import AuthLayout from './layouts/AuthLayout';
import LiveRecorderTab from './pages/LiveRecorderTab';
import RiskGaugeTab from './pages/RiskGaugeTab';
import SessionHistoryTab from './pages/SessionHistoryTab';
import ResultBreakdownTab from './pages/ResultBreakdownTab';
import ReportsTab from './pages/ReportsTab';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import SettingsPage from './pages/SettingsPage';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>
        <Route path="/" element={<DashboardLayout />}>
          <Route index element={<Navigate to="/record" replace />} />
          <Route path="record" element={<LiveRecorderTab />} />
          <Route path="risk/:id" element={<RiskGaugeTab />} />
          <Route path="history" element={<SessionHistoryTab />} />
          <Route path="history/:id" element={<ResultBreakdownTab />} />
          <Route path="reports" element={<ReportsTab />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
