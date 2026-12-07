import { useState, useEffect, useCallback } from "react";
import { CalendarDays, Check, Clock, LogIn, LogOut as LogOutIcon, X } from "lucide-react";
import { api } from "../api";
import { ROLES, useAuth } from "../context/AuthContext";
import AttendanceChart from "./AttendanceChart";

const TODAY = new Date().toLocaleDateString("en-CA");

function StatusBadge({ status }) {
  const styles = {
    PRESENT: "bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300",
    LATE: "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300",
    ABSENT: "bg-red-50 text-red-700 dark:bg-red-950/60 dark:text-red-300",
    HALF_DAY: "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300",
    ON_LEAVE: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${styles[status] || "bg-slate-100 text-slate-700"}`}>
      {status}
    </span>
  );
}

export default function AttendanceTracker({ employees = [] }) {
  const { user } = useAuth();
  const isManager = user?.role === ROLES.ADMIN || user?.role === ROLES.HR;

  const [selectedEmpId, setSelectedEmpId] = useState("");
  const [records, setRecords] = useState([]);
  const [corrections, setCorrections] = useState([]);
  const [loading, setLoading] = useState(false);

  const [markForm, setMarkForm] = useState({ date: TODAY, status: "PRESENT", notes: "" });
  const [corrForm, setCorrForm] = useState({ date: TODAY, requested_status: "PRESENT", reason: "" });
  const [feedback, setFeedback] = useState({ type: "", text: "" });

  const loadAttendance = useCallback(async () => {
    setLoading(true);
    try {
      const params = isManager && selectedEmpId ? { employee_id: selectedEmpId } : {};
      const [attRes, corrRes] = await Promise.all([
        api.get("/attendance", { params }),
        api.get("/attendance/corrections"),
      ]);
      setRecords(attRes.data?.data || []);
      setCorrections(corrRes.data?.data || []);
    } catch {
      setRecords([]);
    } finally {
      setLoading(false);
    }
  }, [isManager, selectedEmpId]);

  useEffect(() => {
    loadAttendance();
  }, [loadAttendance]);

  const handleCheckIn = async () => {
    setFeedback({ type: "", text: "" });
    try {
      await api.post("/attendance/check-in", {});
      setFeedback({ type: "success", text: "Checked in successfully for today." });
      loadAttendance();
    } catch (err) {
      setFeedback({ type: "error", text: err.response?.data?.detail || "Check-in failed." });
    }
  };

  const handleCheckOut = async () => {
    setFeedback({ type: "", text: "" });
    try {
      await api.post("/attendance/check-out", {});
      setFeedback({ type: "success", text: "Checked out successfully." });
      loadAttendance();
    } catch (err) {
      setFeedback({ type: "error", text: err.response?.data?.detail || "Check-out failed." });
    }
  };

  const handleMarkAttendance = async (e) => {
    e.preventDefault();
    if (!selectedEmpId) return;
    setFeedback({ type: "", text: "" });
    try {
      await api.post("/attendance/mark", {
        employee_id: selectedEmpId,
        date: markForm.date,
        status: markForm.status,
        notes: markForm.notes,
      });
      setFeedback({ type: "success", text: "Attendance updated." });
      loadAttendance();
    } catch (err) {
      setFeedback({ type: "error", text: err.response?.data?.detail || "Failed to mark attendance." });
    }
  };

  const handleCorrectionSubmit = async (e) => {
    e.preventDefault();
    setFeedback({ type: "", text: "" });
    try {
      await api.post("/attendance/corrections", corrForm);
      setCorrForm({ date: TODAY, requested_status: "PRESENT", reason: "" });
      setFeedback({ type: "success", text: "Correction request submitted." });
      loadAttendance();
    } catch (err) {
      setFeedback({ type: "error", text: err.response?.data?.detail || "Failed to submit correction." });
    }
  };

  const handleReviewCorrection = async (id, decision) => {
    try {
      await api.patch(`/attendance/corrections/${id}`, { status: decision });
      loadAttendance();
    } catch (err) {
      console.error("Failed to review correction", err);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Attendance Management
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {isManager
              ? "Monitor daily attendance, mark overrides, and review correction requests"
              : "Self-service check-in/out, attendance history, and correction requests"}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={handleCheckIn}
            className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium inline-flex items-center gap-2 cursor-pointer"
          >
            <LogIn className="w-4 h-4" />
            Check In
          </button>
          <button
            type="button"
            onClick={handleCheckOut}
            className="h-10 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 inline-flex items-center gap-2 cursor-pointer"
          >
            <LogOutIcon className="w-4 h-4" />
            Check Out
          </button>
        </div>
      </div>

      {feedback.text && (
        <div
          className={`px-4 py-3 rounded-xl border text-xs font-medium ${
            feedback.type === "success"
              ? "bg-teal-50 border-teal-200 text-teal-800 dark:bg-teal-950/50 dark:border-teal-800 dark:text-teal-300"
              : "bg-red-50 border-red-200 text-red-700 dark:bg-red-950/50 dark:border-red-900 dark:text-red-300"
          }`}
        >
          {feedback.text}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 items-start">
        {/* Left column: Admin/HR Mark OR Employee Correction Request */}
        <div className="space-y-5">
          {isManager ? (
            <form
              onSubmit={handleMarkAttendance}
              className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-5 shadow-2xs space-y-4"
            >
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
                Filter / Mark Attendance
              </h2>
              <div>
                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Employee
                </label>
                <select
                  className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                  value={selectedEmpId}
                  onChange={(e) => setSelectedEmpId(e.target.value)}
                >
                  <option value="">All Employees</option>
                  {employees.map((emp) => (
                    <option key={emp.id} value={emp.employee_code || emp.employee_id}>
                      {emp.full_name} ({emp.employee_code || emp.employee_id})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Date
                </label>
                <input
                  type="date"
                  value={markForm.date}
                  onChange={(e) => setMarkForm((p) => ({ ...p, date: e.target.value }))}
                  className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Status
                </label>
                <select
                  value={markForm.status}
                  onChange={(e) => setMarkForm((p) => ({ ...p, status: e.target.value }))}
                  className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                >
                  <option value="PRESENT">PRESENT</option>
                  <option value="LATE">LATE</option>
                  <option value="HALF_DAY">HALF_DAY</option>
                  <option value="ABSENT">ABSENT</option>
                  <option value="ON_LEAVE">ON_LEAVE</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={!selectedEmpId}
                className="w-full h-10 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-medium cursor-pointer"
              >
                Save Attendance
              </button>
            </form>
          ) : (
            <form
              onSubmit={handleCorrectionSubmit}
              className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-5 shadow-2xs space-y-4"
            >
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
                Request Attendance Correction
              </h2>
              <div>
                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Date
                </label>
                <input
                  type="date"
                  required
                  value={corrForm.date}
                  onChange={(e) => setCorrForm((p) => ({ ...p, date: e.target.value }))}
                  className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Requested Status
                </label>
                <select
                  value={corrForm.requested_status}
                  onChange={(e) => setCorrForm((p) => ({ ...p, requested_status: e.target.value }))}
                  className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                >
                  <option value="PRESENT">PRESENT</option>
                  <option value="HALF_DAY">HALF_DAY</option>
                  <option value="ON_LEAVE">ON_LEAVE</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Reason
                </label>
                <textarea
                  required
                  minLength={3}
                  rows={2}
                  placeholder="Missed punch / field visit…"
                  value={corrForm.reason}
                  onChange={(e) => setCorrForm((p) => ({ ...p, reason: e.target.value }))}
                  className="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                />
              </div>
              <button
                type="submit"
                className="w-full h-10 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium cursor-pointer"
              >
                Submit Correction
              </button>
            </form>
          )}

          {/* Corrections Queue */}
          {corrections.length > 0 && (
            <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-5 shadow-2xs space-y-3">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                <Clock className="w-4 h-4 text-indigo-600" />
                Correction Requests
              </h3>
              <div className="space-y-2.5">
                {corrections.slice(0, 5).map((c) => (
                  <div key={c.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900 dark:text-white">
                        {c.employee_id} · {c.date}
                      </span>
                      <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                        {c.status}
                      </span>
                    </div>
                    <p className="text-slate-500 dark:text-slate-400">
                      {c.requested_status} — {c.reason}
                    </p>
                    {isManager && c.status === "PENDING" && (
                      <div className="flex gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() => handleReviewCorrection(c.id, "APPROVED")}
                          className="px-2.5 py-1 rounded-lg bg-teal-600 text-white font-medium inline-flex items-center gap-1 cursor-pointer"
                        >
                          <Check className="w-3 h-3" /> Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => handleReviewCorrection(c.id, "REJECTED")}
                          className="px-2.5 py-1 rounded-lg border border-red-200 text-red-600 font-medium inline-flex items-center gap-1 cursor-pointer"
                        >
                          <X className="w-3 h-3" /> Reject
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right column: Attendance Table */}
        <div className="lg:col-span-2 bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl shadow-2xs overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
              Attendance Records
            </h2>
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
              {records.length} records
            </span>
          </div>

          {loading ? (
            <div className="py-12 text-center text-sm text-slate-500">Loading attendance…</div>
          ) : records.length === 0 ? (
            <div className="py-14 px-6 text-center">
              <CalendarDays className="w-8 h-8 text-slate-400 mx-auto mb-2" />
              <p className="text-sm font-semibold text-slate-900 dark:text-white">
                No attendance records yet
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Click Check In above or mark attendance to record your first entry.
              </p>
            </div>
          ) : (
            <>
              <AttendanceChart
                records={records.map((r) => ({
                  ...r,
                  status: r.status === "PRESENT" ? "Present" : r.status === "ABSENT" ? "Absent" : "Leave",
                }))}
              />
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="bg-slate-50/70 dark:bg-slate-800/50 border-b border-slate-100 dark:border-slate-800 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      <th className="px-5 py-3">Date</th>
                      <th className="px-5 py-3">Employee</th>
                      <th className="px-5 py-3">Late</th>
                      <th className="px-5 py-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {records.map((rec) => (
                      <tr key={rec.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                        <td className="px-5 py-3 font-mono text-xs text-slate-700 dark:text-slate-200">
                          {rec.date}
                        </td>
                        <td className="px-5 py-3 text-xs font-medium text-slate-700 dark:text-slate-300">
                          {rec.employee_id}
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-500">
                          {rec.late_minutes > 0 ? `${rec.late_minutes}m` : "—"}
                        </td>
                        <td className="px-5 py-3">
                          <StatusBadge status={rec.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
