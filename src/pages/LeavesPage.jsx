import { useEffect, useState } from "react";
import { CalendarOff, Check, Plus, X, Ban } from "lucide-react";
import { api } from "../api";
import { ROLES, useAuth } from "../context/AuthContext";
import KpiCard from "../components/ui/KpiCard";
import SectionCard from "../components/ui/SectionCard";

const TODAY = new Date().toLocaleDateString("en-CA");

export default function LeavesPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === ROLES.ADMIN;
  const isHR = user?.role === ROLES.HR;
  const isManager = isAdmin || isHR;

  const [balances, setBalances] = useState([]);
  const [leaves, setLeaves] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showApply, setShowApply] = useState(false);
  const [form, setForm] = useState({
    leave_type: "CASUAL",
    start_date: TODAY,
    end_date: TODAY,
    reason: "",
  });
  const [error, setError] = useState("");
  const [decisionError, setDecisionError] = useState("");

  const loadData = async () => {
    setLoading(true);
    try {
      const [balRes, listRes] = await Promise.all([
        api.get("/leaves/balances"),
        api.get("/leaves"),
      ]);
      setBalances(balRes.data?.data || []);
      setLeaves(listRes.data?.data || []);
    } catch {
      setBalances([]);
      setLeaves([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleApply = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/leaves", form);
      setForm({ leave_type: "CASUAL", start_date: TODAY, end_date: TODAY, reason: "" });
      setShowApply(false);
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to apply for leave.");
    }
  };

  const handleDecision = async (id, action) => {
    setDecisionError("");
    try {
      await api.patch(`/leaves/${id}/${action}`, {});
      loadData();
    } catch (err) {
      setDecisionError(err.response?.data?.detail || "Action not permitted.");
    }
  };

  const handleCancel = async (id) => {
    setDecisionError("");
    try {
      await api.patch(`/leaves/${id}/cancel`);
      loadData();
    } catch (err) {
      setDecisionError(err.response?.data?.detail || "Failed to cancel leave.");
    }
  };

  const isOwnLeave = (lv) =>
    lv.applicant_user_id === user?.id ||
    (user?.employee_id && lv.employee_id === user.employee_id);

  const canReviewLeave = (lv) => {
    if (!isManager || lv.status !== "PENDING") return false;
    if (isOwnLeave(lv)) return false;
    const applicantRole = lv.applicant_role || ROLES.EMPLOYEE;
    if (isHR && applicantRole !== ROLES.EMPLOYEE) return false;
    return true;
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Leave Management
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Track leave balances, apply for time off, and manage approvals (no self-approval)
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowApply((v) => !v)}
          className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium inline-flex items-center gap-2 self-start sm:self-auto cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          Apply for Leave
        </button>
      </div>

      {/* Balances */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {balances.map((b) => (
          <KpiCard
            key={b.leave_type}
            label={`${b.leave_type} Leave Available`}
            value={`${b.available} days`}
            subtext={`Used ${b.used} of ${b.allocated} annual quota`}
            icon={CalendarOff}
            tone={b.leave_type === "CASUAL" ? "indigo" : b.leave_type === "SICK" ? "amber" : "teal"}
          />
        ))}
      </div>

      {showApply && (
        <SectionCard title="Apply for Leave">
          {isAdmin && (
            <p className="mb-3 text-xs font-medium text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 px-3 py-2 rounded-xl">
              Note: Admin leave requests require approval from another authorized Admin (self-approval is disabled).
            </p>
          )}
          <form onSubmit={handleApply} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                Leave Type
              </label>
              <select
                value={form.leave_type}
                onChange={(e) => setForm((p) => ({ ...p, leave_type: e.target.value }))}
                className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
              >
                <option value="CASUAL">CASUAL</option>
                <option value="SICK">SICK</option>
                <option value="EARNED">EARNED</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                Start Date
              </label>
              <input
                type="date"
                required
                value={form.start_date}
                onChange={(e) => setForm((p) => ({ ...p, start_date: e.target.value }))}
                className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                End Date
              </label>
              <input
                type="date"
                required
                value={form.end_date}
                onChange={(e) => setForm((p) => ({ ...p, end_date: e.target.value }))}
                className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                Reason
              </label>
              <input
                required
                minLength={3}
                placeholder="Reason for leave…"
                value={form.reason}
                onChange={(e) => setForm((p) => ({ ...p, reason: e.target.value }))}
                className="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
              />
            </div>

            {error && <p className="sm:col-span-2 lg:col-span-4 text-xs font-medium text-red-600">{error}</p>}

            <div className="sm:col-span-2 lg:col-span-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowApply(false)}
                className="h-9 px-4 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="h-9 px-4 rounded-xl bg-indigo-600 text-white text-xs font-medium cursor-pointer"
              >
                Submit Request
              </button>
            </div>
          </form>
        </SectionCard>
      )}

      {decisionError && (
        <div className="px-4 py-3 rounded-xl bg-red-50 border border-red-200 text-xs font-medium text-red-700">
          {decisionError}
        </div>
      )}

      {/* Leave History / Approvals Table */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl shadow-2xs overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
            {isManager ? "All Leave Requests" : "My Leave History"}
          </h2>
          <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
            {leaves.length}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="bg-slate-50/70 dark:bg-slate-800/50 border-b border-slate-100 dark:border-slate-800 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                <th className="px-5 py-3">Employee</th>
                <th className="px-5 py-3">Type</th>
                <th className="px-5 py-3">Dates</th>
                <th className="px-5 py-3">Days</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-sm text-slate-500">
                    Loading leave requests…
                  </td>
                </tr>
              ) : leaves.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-sm text-slate-500">
                    No leave requests found.
                  </td>
                </tr>
              ) : (
                leaves.map((lv) => {
                  const own = isOwnLeave(lv);
                  const reviewable = canReviewLeave(lv);
                  return (
                    <tr key={lv.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                      <td className="px-5 py-3">
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-slate-900 dark:text-white">
                            {lv.employee_name || lv.employee_id}
                          </span>
                          {lv.applicant_role && (
                            <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">
                              {lv.applicant_role}
                            </span>
                          )}
                        </div>
                        <div className="text-xs text-slate-500">{lv.reason}</div>
                      </td>
                      <td className="px-5 py-3 text-xs font-semibold text-indigo-600 dark:text-indigo-400">
                        {lv.leave_type}
                      </td>
                      <td className="px-5 py-3 font-mono text-xs text-slate-600 dark:text-slate-300">
                        {lv.start_date} → {lv.end_date}
                      </td>
                      <td className="px-5 py-3 text-xs font-semibold">{lv.total_days}d</td>
                      <td className="px-5 py-3">
                        <span
                          className={`text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                            lv.status === "APPROVED"
                              ? "bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300"
                              : lv.status === "REJECTED"
                              ? "bg-red-50 text-red-700 dark:bg-red-950/60 dark:text-red-300"
                              : lv.status === "CANCELLED"
                              ? "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                              : "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300"
                          }`}
                        >
                          {lv.status}
                        </span>
                      </td>
                      <td className="px-5 py-3 text-right">
                        {lv.status === "PENDING" ? (
                          <div className="inline-flex items-center gap-1.5">
                            {reviewable && (
                              <>
                                <button
                                  type="button"
                                  onClick={() => handleDecision(lv.id, "approve")}
                                  className="h-8 px-2.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-medium inline-flex items-center gap-1 cursor-pointer"
                                >
                                  <Check className="w-3.5 h-3.5" /> Approve
                                </button>
                                <button
                                  type="button"
                                  onClick={() => handleDecision(lv.id, "reject")}
                                  className="h-8 px-2.5 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 text-xs font-medium inline-flex items-center gap-1 cursor-pointer"
                                >
                                  <X className="w-3.5 h-3.5" /> Reject
                                </button>
                              </>
                            )}
                            {own && (
                              <>
                                <span className="text-[11px] text-slate-400 mr-1">
                                  Awaiting approver
                                </span>
                                <button
                                  type="button"
                                  onClick={() => handleCancel(lv.id)}
                                  className="h-8 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 text-xs font-medium inline-flex items-center gap-1 cursor-pointer"
                                >
                                  <Ban className="w-3.5 h-3.5" /> Cancel
                                </button>
                              </>
                            )}
                            {!reviewable && !own && isHR && (
                              <span className="text-[11px] text-slate-400">Admin review required</span>
                            )}
                          </div>
                        ) : (
                          <span className="text-xs text-slate-400">Reviewed</span>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
