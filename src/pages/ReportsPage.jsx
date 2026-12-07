import { useEffect, useState } from "react";
import { Download, BarChart3 } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api } from "../api";
import { ROLES, useAuth } from "../context/AuthContext";
import SectionCard from "../components/ui/SectionCard";

export default function ReportsPage() {
  const { user } = useAuth();
  const isManager = user?.role === ROLES.ADMIN || user?.role === ROLES.HR;

  const [attRows, setAttRows] = useState([]);
  const [leaveRows, setLeaveRows] = useState([]);
  const [deptRows, setDeptRows] = useState([]);

  useEffect(() => {
    let active = true;
    const requests = [
      api.get("/reports/attendance"),
      api.get("/reports/leaves"),
      isManager ? api.get("/reports/departments") : Promise.resolve({ data: { data: [] } }),
    ];
    Promise.all(requests)
      .then(([aRes, lRes, dRes]) => {
        if (!active) return;
        setAttRows(aRes.data?.data || []);
        setLeaveRows(lRes.data?.data || []);
        setDeptRows(dRes.data?.data || []);
      })
      .catch(() => {
        if (!active) return;
        setAttRows([]);
        setLeaveRows([]);
        setDeptRows([]);
      });
    return () => {
      active = false;
    };
  }, [isManager]);

  const handleDownloadCsv = async (endpoint, filename) => {
    try {
      const res = await api.get(`${endpoint}?format=csv`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error("CSV export failed", err);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Reports &amp; Analytics
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {isManager
              ? "Workforce attendance, leave utilization, and department CSV exports"
              : "Your personal attendance and leave summary reports"}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => handleDownloadCsv("/reports/attendance", "attendance-report.csv")}
            className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium inline-flex items-center gap-2 cursor-pointer"
          >
            <Download className="w-4 h-4" />
            Attendance CSV
          </button>
          <button
            type="button"
            onClick={() => handleDownloadCsv("/reports/leaves", "leaves-report.csv")}
            className="h-10 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 inline-flex items-center gap-2 cursor-pointer"
          >
            <Download className="w-4 h-4" />
            Leaves CSV
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard
          title="Attendance Summary"
          subtitle={`${attRows.length} records in scope`}
        >
          {attRows.length === 0 ? (
            <div className="py-10 text-center text-sm text-slate-500">
              <BarChart3 className="w-7 h-7 text-slate-400 mx-auto mb-2" />
              No attendance data recorded yet.
            </div>
          ) : (
            <div className="overflow-x-auto max-h-64">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-100 dark:border-slate-800 text-slate-500">
                    <th className="pb-2">Employee</th>
                    <th className="pb-2">Date</th>
                    <th className="pb-2">Status</th>
                    <th className="pb-2">Late</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {attRows.slice(0, 15).map((r, i) => (
                    <tr key={i}>
                      <td className="py-2 font-medium">{r.employee_id}</td>
                      <td className="py-2 font-mono">{r.date}</td>
                      <td className="py-2">{r.status}</td>
                      <td className="py-2">{r.late_minutes ? `${r.late_minutes}m` : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>

        {isManager ? (
          <SectionCard title="Department Headcount" subtitle="Active employees per department">
            {deptRows.length === 0 ? (
              <div className="py-10 text-center text-sm text-slate-500">
                No department headcount data yet.
              </div>
            ) : (
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={deptRows}>
                    <XAxis dataKey="department" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                    <YAxis axisLine={false} tickLine={false} allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                    <Tooltip />
                    <Bar dataKey="active_employees" name="Active Employees" fill="#4F46E5" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </SectionCard>
        ) : (
          <SectionCard title="Leave Utilization" subtitle={`${leaveRows.length} requests`}>
            {leaveRows.length === 0 ? (
              <div className="py-10 text-center text-sm text-slate-500">
                No leave requests recorded yet.
              </div>
            ) : (
              <div className="space-y-2.5">
                {leaveRows.slice(0, 6).map((l, i) => (
                  <div key={i} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center justify-between text-xs">
                    <div>
                      <span className="font-semibold">{l.leave_type}</span> · {l.start_date} → {l.end_date}
                    </div>
                    <span className="font-semibold text-indigo-600">{l.status}</span>
                  </div>
                ))}
              </div>
            )}
          </SectionCard>
        )}
      </div>
    </div>
  );
}
