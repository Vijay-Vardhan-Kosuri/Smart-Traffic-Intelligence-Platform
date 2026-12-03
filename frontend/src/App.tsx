import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { AppShell } from './components/layout/AppShell';
import { LoadingState } from './components/common/UIPrimitives';

import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/auth/LoginPage';
import { RegisterPage } from './pages/auth/RegisterPage';
import { ForgotPasswordPage } from './pages/auth/ForgotPasswordPage';
import { ProfilePage } from './pages/auth/ProfilePage';

import { MainIntelligenceDashboard } from './pages/dashboards/MainIntelligenceDashboard';
import { TrafficSearchPage } from './pages/modules/TrafficSearchPage';
import { CongestionPredictionPage } from './pages/modules/CongestionPredictionPage';
import { AccidentRiskPage } from './pages/modules/AccidentRiskPage';
import { AccidentHotspotsPage } from './pages/modules/AccidentHotspotsPage';
import { PeakForecastingPage } from './pages/modules/PeakForecastingPage';
import { RouteRecommendationPage } from './pages/modules/RouteRecommendationPage';
import { InteractiveMapPage } from './pages/modules/InteractiveMapPage';
import { DatasetManagementPage } from './pages/modules/DatasetManagementPage';
import { MLManagementPage } from './pages/modules/MLManagementPage';
import { AlertsIncidentsPage } from './pages/modules/AlertsIncidentsPage';
import { ReportsPage } from './pages/modules/ReportsPage';
import { UserRoleManagementPage } from './pages/admin/UserRoleManagementPage';
import { AuditLogsPage } from './pages/admin/AuditLogsPage';
import type { RoleSlug } from './types';

const ProtectedRoute: React.FC<{
  children: React.ReactNode;
  roles?: RoleSlug[];
  perm?: string;
}> = ({ children, roles, perm }) => {
  const { isAuthenticated, loading, hasRole, hasPermission } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F7F7F5]">
        <LoadingState label="Verifying session & RBAC permissions..." />
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  if (roles && !hasRole(...roles)) {
    return <Navigate to="/dashboard" replace />;
  }
  if (perm && !hasPermission(perm)) {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            <Route
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route path="/dashboard" element={<MainIntelligenceDashboard />} />
              <Route path="/search" element={<TrafficSearchPage />} />
              <Route
                path="/congestion-predict"
                element={
                  <ProtectedRoute perm="traffic.predict">
                    <CongestionPredictionPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/accident-risk"
                element={
                  <ProtectedRoute perm="accidents.predict">
                    <AccidentRiskPage />
                  </ProtectedRoute>
                }
              />
              <Route path="/hotspots" element={<AccidentHotspotsPage />} />
              <Route path="/forecasting" element={<PeakForecastingPage />} />
              <Route path="/routes" element={<RouteRecommendationPage />} />
              <Route path="/map" element={<InteractiveMapPage />} />
              <Route path="/alerts" element={<AlertsIncidentsPage />} />
              <Route
                path="/datasets"
                element={
                  <ProtectedRoute perm="datasets.view">
                    <DatasetManagementPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/ml-models"
                element={
                  <ProtectedRoute perm="ml.view">
                    <MLManagementPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/reports"
                element={
                  <ProtectedRoute perm="reports.generate">
                    <ReportsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/users"
                element={
                  <ProtectedRoute roles={['super_admin']}>
                    <UserRoleManagementPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/audit"
                element={
                  <ProtectedRoute roles={['super_admin']}>
                    <AuditLogsPage />
                  </ProtectedRoute>
                }
              />
              <Route path="/profile" element={<ProfilePage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
};

export default App;
