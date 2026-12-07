import { ROLES, useAuth } from "../context/AuthContext";
import AdminDashboard from "./admin/AdminDashboard";
import HrDashboard from "./hr/HrDashboard";
import EmployeeDashboard from "./employee/EmployeeDashboard";

export default function DashboardPage({ employees }) {
  const { user } = useAuth();

  if (user?.role === ROLES.ADMIN) {
    return <AdminDashboard employees={employees} />;
  }
  if (user?.role === ROLES.HR) {
    return <HrDashboard employees={employees} />;
  }
  return <EmployeeDashboard />;
}
