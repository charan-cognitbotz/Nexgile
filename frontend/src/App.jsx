import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { ThemeProvider } from './context/ThemeContext'
import { ProtectedRoute } from './routes/ProtectedRoute'
import AppShell from './layouts/AppShell'
import LoginPage from './pages/auth/LoginPage'
import RegisterPage from './pages/auth/RegisterPage'
import ForgotPasswordPage from './pages/auth/ForgotPasswordPage'
import ResetPasswordPage from './pages/auth/ResetPasswordPage'
import AccessDeniedPage from './pages/auth/AccessDeniedPage'
import DashboardPage from './modules/dashboard/DashboardPage'
import ProjectsPage from './modules/projects/ProjectsPage'
import ProductionPage from './modules/production/ProductionPage'
import QualityPage from './modules/quality/QualityPage'
import SupplyChainPage from './modules/supply-chain/SupplyChainPage'
import AfterSalesPage from './modules/after-sales/AfterSalesPage'
import CollaborationPage from './modules/collaboration/CollaborationPage'
import AnalyticsPage from './modules/analytics/AnalyticsPage'
import IntegrationsPage from './modules/integrations/IntegrationsPage'
import UserManagementPage from './pages/UserManagementPage'
import ProfilePage from './pages/ProfilePage'
import SettingsPage from './pages/SettingsPage'
import ChangePasswordPage from './pages/ChangePasswordPage'

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Auth Routes */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route path="/access-denied" element={<AccessDeniedPage />} />

            {/* Protected Portal Routes */}
            <Route element={<ProtectedRoute />}>
              <Route element={<AppShell />}>
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route path="/change-password" element={<ChangePasswordPage />} />

                <Route element={<ProtectedRoute requiredPermission="projects:read" />}>
                  <Route path="/projects" element={<ProjectsPage />} />
                </Route>

                <Route element={<ProtectedRoute requiredPermission="production:read" />}>
                  <Route path="/production" element={<ProductionPage />} />
                </Route>

                <Route element={<ProtectedRoute requiredPermission="quality:read" />}>
                  <Route path="/quality" element={<QualityPage />} />
                </Route>

                <Route element={<ProtectedRoute requiredPermission="supply_chain:read" />}>
                  <Route path="/supply-chain" element={<SupplyChainPage />} />
                </Route>

                <Route element={<ProtectedRoute requiredPermission="after_sales:read" />}>
                  <Route path="/after-sales" element={<AfterSalesPage />} />
                </Route>

                <Route element={<ProtectedRoute requiredPermission="documents:read" />}>
                  <Route path="/collaboration" element={<CollaborationPage />} />
                </Route>

                <Route element={<ProtectedRoute requiredPermission="analytics:read" />}>
                  <Route path="/analytics" element={<AnalyticsPage />} />
                </Route>

                <Route path="/integrations" element={<IntegrationsPage />} />

                <Route element={<ProtectedRoute adminOnly />}>
                  <Route path="/users" element={<UserManagementPage />} />
                </Route>
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  )
}

export default App
