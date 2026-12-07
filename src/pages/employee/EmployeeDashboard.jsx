import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Clock,
  CalendarCheck,
  CalendarOff,
  Sparkles,
  LogIn,
  LogOut as LogOutIcon,
  CalendarDays,
} from "lucide-react";
import { api } from "../../api";
import { useAuth } from "../../context/AuthContext";
import KpiCard from "../../components/ui/KpiCard";
import SectionCard from "../../components/ui/SectionCard";

export default function EmployeeDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);
  const [punchMsg, setPunchMsg] = useState("");

  const loadOverview = async () => {
    try {
      const res = await api.get("/dashboard/overview");
      setOverview(res.data?.data || null);
    } catch {
      setOverview(null);
    }
  };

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

  const handleCheckIn = async () => {
    setPunchMsg("");
    try {
      await api.post("/attendance/check-in", {});
      setPunchMsg("Checked in for today.");
      loadOverview();
    } catch (err) {
      setPunchMsg(err.response?.data?.detail || "Check-in failed.");
    }
  };

  const handleCheckOut = async () => {
    setPunchMsg("");
    try {
      await api.post("/attendance/check-out", {});
      setPunchMsg("Checked out for today.");
      loadOverview();
    } catch (err) {
      setPunchMsg(err.response?.data?.detail || "Check-out failed.");
    }
  };

  const balances = overview?.leave_balances || [];
  const casual = balances.find((b) => b.leave_type === "CASUAL");
  const sick = balances.find((b) => b.leave_type === "SICK");
  const recentAttendance = overview?.recent_attendance || [];
  const holidays = overview?.upcoming_holidays || [];

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-6 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-5">
        <div>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 mb-2">
            Employee Self-Service
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Welcome back, {user?.name?.split(" ")[0] || "Team Member"}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {user?.designation || "Employee"} · {user?.department || "General"} · {user?.employee_id}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {!overview?.today_checked_in ? (
            <button
              type="button"
              onClick={handleCheckIn}
              className="h-11 px-5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold inline-flex items-center gap-2 shadow-xs cursor-pointer"
            >
              <LogIn className="w-4 h-4" />
              Check In Now
            </button>
          ) : !overview?.today_checked_out ? (
            <button
              type="button"
              onClick={handleCheckOut}
              className="h-11 px-5 rounded-xl bg-slate-900 hover:bg-slate-800 dark:bg-slate-700 dark:hover:bg-slate-600 text-white text-sm font-semibold inline-flex items-center gap-2 cursor-pointer"
            >
              <LogOutIcon className="w-4 h-4" />
              Check Out
            </button>
          ) : (
            <span className="text-xs font-semibold px-3.5 py-2.5 rounded-xl bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300">
              Today&apos;s shift completed
            </span>
          )}

          <button
            type="button"
            onClick={() => navigate("/leaves")}
            className="h-11 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer"
          >
            Apply for Leave
          </button>
        </div>
      </div>

      {punchMsg && (
        <div className="px-4 py-2.5 rounded-xl bg-teal-50 border border-teal-200 text-xs font-medium text-teal-800">
          {punchMsg}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          label="My Attendance Rate"
          value={`${overview?.attendance_rate ?? 0}%`}
          subtext={`${overview?.total_records ?? 0} recorded days`}
          icon={CalendarCheck}
          tone="teal"
        />
        <KpiCard
          label="Casual Leave Available"
          value={`${casual?.available ?? 12} days`}
          subtext={`Used ${casual?.used ?? 0} of ${casual?.allocated ?? 12}`}
          icon={CalendarOff}
          tone="indigo"
        />
        <KpiCard
          label="Sick Leave Available"
          value={`${sick?.available ?? 8} days`}
          subtext={`Used ${sick?.used ?? 0} of ${sick?.allocated ?? 8}`}
          icon={Sparkles}
          tone="amber"
        />
        <KpiCard
          label="Pending Leave Requests"
          value={overview?.pending_leaves ?? 0}
          subtext="Awaiting review"
          icon={Clock}
          tone="slate"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <SectionCard
          title="My Recent Attendance"
          subtitle="Latest recorded workdays"
          className="lg:col-span-2"
        >
          {recentAttendance.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No attendance records yet. Click Check In Now to log today&apos;s attendance.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-100 dark:border-slate-800 text-xs font-semibold text-slate-500 dark:text-slate-400">
                    <th className="pb-3">Date</th>
                    <th className="pb-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {recentAttendance.map((row) => (
                    <tr key={row.id}>
                      <td className="py-3 font-mono text-xs text-slate-900 dark:text-white">{row.date}</td>
                      <td className="py-3">
                        <span
                          className={`text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                            row.status === "PRESENT"
                              ? "bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300"
                              : "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300"
                          }`}
                        >
                          {row.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>

        <SectionCard title="Upcoming Holidays" subtitle="Company holiday calendar">
          {holidays.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">No holidays scheduled.</p>
          ) : (
            <div className="space-y-3">
              {holidays.map((h) => (
                <div
                  key={h.id}
                  className="flex items-center gap-3 p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60"
                >
                  <div className="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 flex items-center justify-center shrink-0">
                    <CalendarDays className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                      {h.name}
                    </p>
                    <p className="text-xs font-mono text-slate-500 dark:text-slate-400">
                      {h.date}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </SectionCard>
      </div>
    </div>
  );
}
