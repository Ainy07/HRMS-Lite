import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Users,
  CalendarOff,
  AlertTriangle,
  UserCheck,
  Check,
  X,
  ArrowUpRight,
} from "lucide-react";
import { api } from "../../api";
import { useAuth } from "../../context/AuthContext";
import KpiCard from "../../components/ui/KpiCard";
import SectionCard from "../../components/ui/SectionCard";

export default function HrDashboard({ employees = [] }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);
  const [pendingLeaves, setPendingLeaves] = useState([]);
  const [errorMsg, setErrorMsg] = useState("");

  const loadData = async () => {
    try {
      const [ovRes, lvRes] = await Promise.all([
        api.get("/dashboard/overview"),
        api.get("/leaves", { params: { status: "PENDING", limit: 10 } }),
      ]);
      setOverview(ovRes.data?.data || null);
      const allPending = lvRes.data?.data || [];
      // HR only reviews Employee leave requests (never own, HR, or Admin leaves)
      setPendingLeaves(
        allPending.filter(
          (l) =>
            l.applicant_role === "EMPLOYEE" &&
            l.employee_id !== user?.employee_id &&
            l.applicant_user_id !== user?.id
        )
      );
    } catch {
      setOverview(null);
      setPendingLeaves([]);
    }
  };

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get("/dashboard/overview"),
      api.get("/leaves", { params: { status: "PENDING", limit: 10 } }),
    ])
      .then(([ovRes, lvRes]) => {
        if (!active) return;
        setOverview(ovRes.data?.data || null);
        const allPending = lvRes.data?.data || [];
        setPendingLeaves(
          allPending.filter(
            (l) =>
              l.applicant_role === "EMPLOYEE" &&
              l.employee_id !== user?.employee_id &&
              l.applicant_user_id !== user?.id
          )
        );
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [user?.employee_id, user?.id]);

  const handleDecision = async (id, action) => {
    setErrorMsg("");
    try {
      await api.patch(`/leaves/${id}/${action}`, {});
      loadData();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || "Unable to process leave decision.");
    }
  };

  const exceptions = overview?.attendance_exceptions || [];
  const todayAtt = overview?.today_attendance || { present: 0, absent: 0, on_leave: 0 };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300 mb-2">
            HR Operations Workspace
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            HR Operations Dashboard
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Daily attendance exceptions, employee leave reviews, and directory operations
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => navigate("/attendance")}
            className="h-10 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer"
          >
            Attendance Log
          </button>
          <button
            type="button"
            onClick={() => navigate("/employees")}
            className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium shadow-xs cursor-pointer"
          >
            Manage Employees
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          label="Active Employees"
          value={overview?.active_employees ?? employees.length}
          subtext={`${overview?.departments_count ?? 0} departments`}
          icon={Users}
          tone="indigo"
        />
        <KpiCard
          label="Pending Employee Leaves"
          value={overview?.pending_leaves ?? pendingLeaves.length}
          subtext="Awaiting HR decision"
          icon={CalendarOff}
          tone="amber"
        />
        <KpiCard
          label="Attendance Exceptions"
          value={exceptions.length}
          subtext="Late or absent today"
          icon={AlertTriangle}
          tone="red"
        />
        <KpiCard
          label="Present Today"
          value={todayAtt.present}
          subtext={`${todayAtt.on_leave} on leave`}
          icon={UserCheck}
          tone="teal"
        />
      </div>

      {errorMsg && (
        <div className="px-4 py-3 rounded-xl bg-red-50 border border-red-200 text-xs font-medium text-red-700">
          {errorMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <SectionCard
          title="Employee Leave Approval Queue"
          subtitle="HR can review Employee requests (HR &amp; Admin leaves go to Admin)"
          action={
            <button
              type="button"
              onClick={() => navigate("/leaves")}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 inline-flex items-center gap-1 cursor-pointer"
            >
              Open Leave Module <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          }
          className="lg:col-span-2"
        >
          {pendingLeaves.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No pending employee leave requests right now.
            </p>
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {pendingLeaves.map((req) => (
                <div key={req.id} className="py-3.5 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        {req.employee_name || req.employee_id}
                      </span>
                      <span className="text-xs font-medium text-indigo-600 dark:text-indigo-400">
                        {req.leave_type}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                      {req.start_date} → {req.end_date} ({req.total_days}d) · {req.reason}
                    </p>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      onClick={() => handleDecision(req.id, "approve")}
                      className="h-8 px-3 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-medium inline-flex items-center gap-1 cursor-pointer"
                    >
                      <Check className="w-3.5 h-3.5" /> Approve
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDecision(req.id, "reject")}
                      className="h-8 px-3 rounded-lg border border-red-200 dark:border-red-900 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/40 text-xs font-medium inline-flex items-center gap-1 cursor-pointer"
                    >
                      <X className="w-3.5 h-3.5" /> Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </SectionCard>

        <SectionCard title="Today's Attendance Exceptions" subtitle="Late arrivals &amp; absences">
          {exceptions.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No attendance exceptions logged today.
            </p>
          ) : (
            <div className="space-y-3">
              {exceptions.map((ex) => (
                <div
                  key={ex.id}
                  className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900 dark:text-white">
                      {ex.employee_id}
                    </span>
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300">
                      {ex.status}
                    </span>
                  </div>
                  {ex.late_minutes > 0 && (
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                      Late by {ex.late_minutes} minutes
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </SectionCard>
      </div>
    </div>
  );
}
