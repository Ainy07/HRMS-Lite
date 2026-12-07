import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Users,
  Building2,
  CalendarCheck,
  ShieldCheck,
  ArrowUpRight,
  FileClock,
  Settings,
  UserPlus,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { api } from "../../api";
import KpiCard from "../../components/ui/KpiCard";
import SectionCard from "../../components/ui/SectionCard";

const DEPT_COLORS = ["#4F46E5", "#0D9488", "#F59E0B", "#64748B", "#6366F1"];

export default function AdminDashboard({ employees = [] }) {
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);

  useEffect(() => {
    let active = true;
    api
      .get("/dashboard/overview")
      .then((res) => {
        if (active) setOverview(res.data?.data || null);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const totalEmployees = overview?.total_employees ?? employees.length;
  const totalHrUsers = overview?.total_hr_users ?? 0;
  const pendingLeaves = overview?.pending_leaves ?? 0;
  const todayAtt = overview?.today_attendance || { present: 0, absent: 0, on_leave: 0 };
  const overallAtt = overview?.overall_attendance || { present: 0, absent: 0, on_leave: 0 };
  const hasTodayData = todayAtt.present + todayAtt.absent + todayAtt.on_leave > 0;
  const activeAtt = hasTodayData ? todayAtt : overallAtt;
  const deptDist = overview?.department_distribution || [];
  const recentAudits = overview?.recent_audits || [];

  const attendanceChartData = [
    { label: "Present", count: activeAtt.present },
    { label: "Absent", count: activeAtt.absent },
    { label: "On Leave", count: activeAtt.on_leave },
  ];
  const hasAnyAttData = activeAtt.present + activeAtt.absent + activeAtt.on_leave > 0;

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 mb-2">
            Admin Control Center
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Company Overview
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Organization-wide workforce analytics, HR governance, and audit trail
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => navigate("/users")}
            className="h-10 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 inline-flex items-center gap-2 cursor-pointer"
          >
            <ShieldCheck className="w-4 h-4 text-indigo-600" />
            Manage Users
          </button>
          <button
            type="button"
            onClick={() => navigate("/employees")}
            className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium inline-flex items-center gap-2 shadow-xs cursor-pointer"
          >
            <UserPlus className="w-4 h-4" />
            Employee Directory
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          label="Total Employees"
          value={totalEmployees}
          subtext={`${overview?.active_employees ?? totalEmployees} active`}
          icon={Users}
          tone="indigo"
        />
        <KpiCard
          label="Active HR Users"
          value={totalHrUsers}
          subtext={`${overview?.departments_count ?? deptDist.length} departments`}
          icon={ShieldCheck}
          tone="teal"
        />
        <KpiCard
          label="Today's Attendance"
          value={todayAtt.present}
          subtext={`${todayAtt.on_leave} on leave · ${todayAtt.absent} absent`}
          icon={CalendarCheck}
          tone="indigo"
        />
        <KpiCard
          label="Pending Leave Approvals"
          value={pendingLeaves}
          subtext={`${overview?.pending_corrections ?? 0} attendance corrections`}
          icon={FileClock}
          tone="amber"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <SectionCard
          title={hasTodayData ? "Company-Wide Today Attendance" : "Company-Wide Overall Attendance"}
          subtitle={
            hasTodayData
              ? "Live status breakdown across all employees today"
              : "No punches logged today yet — showing all-time recorded attendance"
          }
          className="lg:col-span-2"
        >
          {!hasAnyAttData ? (
            <div className="h-60 flex flex-col items-center justify-center text-center">
              <CalendarCheck className="w-8 h-8 text-slate-400 mb-2" />
              <p className="text-sm font-semibold text-slate-900 dark:text-white">
                No attendance records yet
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Check in or mark attendance in the Attendance module to populate this chart.
              </p>
            </div>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={attendanceChartData} barSize={48}>
                  <XAxis dataKey="label" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <YAxis axisLine={false} tickLine={false} allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Records" fill="#4F46E5" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </SectionCard>

        <SectionCard title="Department Distribution" subtitle="Active headcount by department">
          {deptDist.length === 0 ? (
            <div className="py-12 text-center text-xs text-slate-500">
              No department headcount data yet.
            </div>
          ) : (
            <>
              <div className="h-44">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={deptDist}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={44}
                      outerRadius={70}
                      paddingAngle={3}
                      strokeWidth={0}
                    >
                      {deptDist.map((_, idx) => (
                        <Cell key={idx} fill={DEPT_COLORS[idx % DEPT_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 space-y-1.5">
                {deptDist.map((d, idx) => (
                  <div key={d.name} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2 text-slate-600 dark:text-slate-300">
                      <span
                        className="w-2.5 h-2.5 rounded-full"
                        style={{ backgroundColor: DEPT_COLORS[idx % DEPT_COLORS.length] }}
                      />
                      <span>{d.name}</span>
                    </div>
                    <span className="font-semibold text-slate-900 dark:text-white">{d.value}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </SectionCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <SectionCard
          title="Recent Administrative Activity"
          subtitle="Append-only security & policy audit trail"
          action={
            <button
              type="button"
              onClick={() => navigate("/audit-logs")}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 inline-flex items-center gap-1 cursor-pointer"
            >
              View all <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          }
          className="lg:col-span-2"
        >
          {recentAudits.length === 0 ? (
            <p className="text-xs text-slate-500 py-4">No audit events recorded yet.</p>
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {recentAudits.map((item) => (
                <div key={item.id} className="py-3 first:pt-0 last:pb-0 flex items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-medium text-slate-900 dark:text-white">
                      {item.details || item.action}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                      {item.action} · {item.actor_email || "System"}
                    </p>
                  </div>
                  <span className="text-xs font-mono text-slate-400 shrink-0">{item.resource}</span>
                </div>
              ))}
            </div>
          )}
        </SectionCard>

        <SectionCard title="Admin Controls" subtitle="Governance & configuration">
          <div className="space-y-2.5">
            {[
              { label: "User & Role Permissions", path: "/users", icon: ShieldCheck },
              { label: "Company & Leave Policies", path: "/settings", icon: Settings },
              { label: "Departments", path: "/departments", icon: Building2 },
              { label: "Leave Approvals", path: "/leaves", icon: ArrowUpRight },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.path}
                  type="button"
                  onClick={() => navigate(item.path)}
                  className="w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl border border-slate-200/80 dark:border-slate-800 hover:border-indigo-300 hover:bg-indigo-50/40 dark:hover:bg-indigo-950/30 text-sm font-medium text-slate-700 dark:text-slate-200 transition-colors cursor-pointer"
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                    {item.label}
                  </span>
                  <ArrowUpRight className="w-4 h-4 text-slate-400" />
                </button>
              );
            })}
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
