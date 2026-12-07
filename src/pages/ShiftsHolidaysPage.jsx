import { useEffect, useState } from "react";
import { CalendarDays, Clock, Plus, Trash2 } from "lucide-react";
import { api } from "../api";
import { ROLES, useAuth } from "../context/AuthContext";
import SectionCard from "../components/ui/SectionCard";

export default function ShiftsHolidaysPage() {
  const { user } = useAuth();
  const isManager = user?.role === ROLES.ADMIN || user?.role === ROLES.HR;

  const [shifts, setShifts] = useState([]);
  const [holidays, setHolidays] = useState([]);
  const [shiftForm, setShiftForm] = useState({ name: "", start_time: "09:30", end_time: "18:30" });
  const [holidayForm, setHolidayForm] = useState({ name: "", date: "" });

  const loadAll = async () => {
    try {
      const [sRes, hRes] = await Promise.all([api.get("/shifts"), api.get("/holidays")]);
      setShifts(sRes.data?.data || []);
      setHolidays(hRes.data?.data || []);
    } catch {
      setShifts([]);
      setHolidays([]);
    }
  };

  useEffect(() => {
    let active = true;
    Promise.all([api.get("/shifts"), api.get("/holidays")])
      .then(([sRes, hRes]) => {
        if (!active) return;
        setShifts(sRes.data?.data || []);
        setHolidays(hRes.data?.data || []);
      })
      .catch(() => {
        if (!active) return;
        setShifts([]);
        setHolidays([]);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleAddShift = async (e) => {
    e.preventDefault();
    try {
      await api.post("/shifts", shiftForm);
      setShiftForm({ name: "", start_time: "09:30", end_time: "18:30" });
      loadAll();
    } catch (err) {
      console.error("Failed to create shift", err);
    }
  };

  const handleAddHoliday = async (e) => {
    e.preventDefault();
    try {
      await api.post("/holidays", holidayForm);
      setHolidayForm({ name: "", date: "" });
      loadAll();
    } catch (err) {
      console.error("Failed to add holiday", err);
    }
  };

  const handleDeleteHoliday = async (id) => {
    try {
      await api.delete(`/holidays/${id}`);
      loadAll();
    } catch (err) {
      console.error("Failed to delete holiday", err);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Shifts &amp; Holidays
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          {isManager
            ? "Configure work shifts, weekly offs, and the company holiday calendar"
            : "View-only schedule of company shifts and upcoming holidays"}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Shifts */}
        <SectionCard title="Work Shifts" subtitle="Standard shift timings and grace periods">
          {isManager && (
            <form onSubmit={handleAddShift} className="mb-4 pb-4 border-b border-slate-100 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-4 gap-2.5">
              <input
                required
                placeholder="Shift Name"
                value={shiftForm.name}
                onChange={(e) => setShiftForm((p) => ({ ...p, name: e.target.value }))}
                className="sm:col-span-2 h-9 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
              />
              <input
                type="time"
                value={shiftForm.start_time}
                onChange={(e) => setShiftForm((p) => ({ ...p, start_time: e.target.value }))}
                className="h-9 px-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
              />
              <button
                type="submit"
                className="h-9 px-3 rounded-xl bg-indigo-600 text-white text-xs font-medium inline-flex items-center justify-center gap-1 cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
          )}

          <div className="space-y-2.5">
            {shifts.map((s) => (
              <div
                key={s.id}
                className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center justify-between gap-3"
              >
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
                    <Clock className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-white">{s.name}</div>
                    <div className="text-xs text-slate-500">
                      {s.start_time} – {s.end_time} · {s.grace_period_minutes}m grace
                    </div>
                  </div>
                </div>
                <span className="text-[11px] font-medium text-slate-500">
                  Off: {(s.weekly_offs || []).join(", ")}
                </span>
              </div>
            ))}
          </div>
        </SectionCard>

        {/* Holidays */}
        <SectionCard title="Company Holiday Calendar" subtitle="Observed public and company holidays">
          {isManager && (
            <form onSubmit={handleAddHoliday} className="mb-4 pb-4 border-b border-slate-100 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-4 gap-2.5">
              <input
                required
                placeholder="Holiday Name"
                value={holidayForm.name}
                onChange={(e) => setHolidayForm((p) => ({ ...p, name: e.target.value }))}
                className="sm:col-span-2 h-9 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
              />
              <input
                required
                type="date"
                value={holidayForm.date}
                onChange={(e) => setHolidayForm((p) => ({ ...p, date: e.target.value }))}
                className="h-9 px-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
              />
              <button
                type="submit"
                className="h-9 px-3 rounded-xl bg-indigo-600 text-white text-xs font-medium inline-flex items-center justify-center gap-1 cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
          )}

          <div className="space-y-2.5">
            {holidays.map((h) => (
              <div
                key={h.id}
                className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center justify-between gap-3"
              >
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-teal-50 dark:bg-teal-950/60 text-teal-600 dark:text-teal-400 flex items-center justify-center">
                    <CalendarDays className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-white">{h.name}</div>
                    <div className="text-xs font-mono text-slate-500">{h.date}</div>
                  </div>
                </div>
                {isManager && (
                  <button
                    type="button"
                    onClick={() => handleDeleteHoliday(h.id)}
                    className="p-1.5 rounded-lg text-red-500 hover:bg-red-50 dark:hover:bg-red-950/40 cursor-pointer"
                    aria-label="Delete holiday"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            ))}
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
