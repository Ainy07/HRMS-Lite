import { useState, useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { api } from "./api";
import { AuthProvider, ROLES, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import AppLayout from "./components/layout/AppLayout";
import ProtectedRoute from "./routes/ProtectedRoute";
import LoginPage from "./pages/auth/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import ProfilePage from "./pages/ProfilePage";
import DepartmentsPage from "./pages/DepartmentsPage";
import UsersPage from "./pages/admin/UsersPage";
import LeavesPage from "./pages/LeavesPage";
import ShiftsHolidaysPage from "./pages/ShiftsHolidaysPage";
import ReportsPage from "./pages/ReportsPage";
import AuditLogsPage from "./pages/admin/AuditLogsPage";
import SettingsPage from "./pages/admin/SettingsPage";
import EmployeeList from "./components/EmployeeList";
import AttendanceTracker from "./components/AttendanceTracker";

function AppRoutes() {
  const { user } = useAuth();
  const [employees, setEmployees] = useState([]);
  const [globalSearch, setGlobalSearch] = useState("");

  const canManageEmployees = user?.role === ROLES.ADMIN || user?.role === ROLES.HR;

  const refreshEmployees = async () => {
    if (!canManageEmployees) return;
    try {
      const res = await api.get("/employees");
      const list = res.data?.data ?? res.data;
      setEmployees(Array.isArray(list) ? list : []);
    } catch (err) {
      console.error("Failed to fetch employees", err);
    }
  };

  useEffect(() => {
    if (!canManageEmployees) return;
    let active = true;
    api
      .get("/employees")
      .then((res) => {
        if (active) {
          const list = res.data?.data ?? res.data;
          setEmployees(Array.isArray(list) ? list : []);
        }
      })
      .catch((err) => {
        console.error("Failed to fetch employees", err);
      });
    return () => {
      active = false;
    };
  }, [canManageEmployees]);

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppLayout searchQuery={globalSearch} onSearchChange={setGlobalSearch} />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage employees={employees} />} />

        <Route
          path="employees"
          element={
            <ProtectedRoute allowedRoles={[ROLES.ADMIN, ROLES.HR]}>
              <EmployeeList
                employees={employees}
                onRefresh={refreshEmployees}
                externalSearch={globalSearch}
              />
            </ProtectedRoute>
          }
        />

        <Route
          path="departments"
          element={
            <ProtectedRoute allowedRoles={[ROLES.ADMIN, ROLES.HR]}>
              <DepartmentsPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="attendance"
          element={<AttendanceTracker employees={employees} />}
        />

        <Route path="leaves" element={<LeavesPage />} />

        <Route path="shifts-holidays" element={<ShiftsHolidaysPage />} />

        <Route path="reports" element={<ReportsPage />} />

        <Route
          path="users"
          element={
            <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
              <UsersPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="audit-logs"
          element={
            <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
              <AuditLogsPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="settings"
          element={
            <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
              <SettingsPage />
            </ProtectedRoute>
          }
        />

        <Route path="profile" element={<ProfilePage />} />
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </ThemeProvider>
  );
}
