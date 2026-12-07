import { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { api } from "../../api";
import SectionCard from "../../components/ui/SectionCard";

export default function SettingsPage() {
  const [form, setForm] = useState({
    company_name: "",
    timezone: "Asia/Kolkata",
    shift_start_time: "09:30",
    grace_period_minutes: 15,
    casual_leave_quota: 12,
    sick_leave_quota: 8,
    earned_leave_quota: 15,
  });
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get("/settings")
      .then((res) => {
        if (active && res.data?.data) {
          setForm(res.data.data);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSavedMsg("");
    try {
      const res = await api.patch("/settings", {
        ...form,
        grace_period_minutes: Number(form.grace_period_minutes),
        casual_leave_quota: Number(form.casual_leave_quota),
        sick_leave_quota: Number(form.sick_leave_quota),
        earned_leave_quota: Number(form.earned_leave_quota),
      });
      if (res.data?.data) setForm(res.data.data);
      setSavedMsg("Settings saved successfully.");
    } catch (err) {
      console.error("Failed to save settings", err);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Company Settings
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Manage company profile, attendance grace rules, and annual leave quotas
        </p>
      </div>

      <SectionCard title="Organization &amp; Policy Configuration">
        <form onSubmit={handleSave} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
              Company Name
            </label>
            <input
              value={form.company_name}
              onChange={(e) => setForm((p) => ({ ...p, company_name: e.target.value }))}
              className="w-full h-10 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
              Timezone
            </label>
            <input
              value={form.timezone}
              onChange={(e) => setForm((p) => ({ ...p, timezone: e.target.value }))}
              className="w-full h-10 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
              Default Shift Start
            </label>
            <input
              type="time"
              value={form.shift_start_time}
              onChange={(e) => setForm((p) => ({ ...p, shift_start_time: e.target.value }))}
              className="w-full h-10 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
              Grace Period (Minutes)
            </label>
            <input
              type="number"
              min={0}
              max={120}
              value={form.grace_period_minutes}
              onChange={(e) => setForm((p) => ({ ...p, grace_period_minutes: e.target.value }))}
              className="w-full h-10 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
              Casual Leave Quota
            </label>
            <input
              type="number"
              min={0}
              value={form.casual_leave_quota}
              onChange={(e) => setForm((p) => ({ ...p, casual_leave_quota: e.target.value }))}
              className="w-full h-10 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
              Sick Leave Quota
            </label>
            <input
              type="number"
              min={0}
              value={form.sick_leave_quota}
              onChange={(e) => setForm((p) => ({ ...p, sick_leave_quota: e.target.value }))}
              className="w-full h-10 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
            />
          </div>

          {savedMsg && (
            <p className="sm:col-span-2 text-xs font-medium text-teal-600 dark:text-teal-400">
              {savedMsg}
            </p>
          )}

          <div className="sm:col-span-2 flex justify-end pt-2">
            <button
              type="submit"
              className="h-10 px-5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium inline-flex items-center gap-2 cursor-pointer"
            >
              <Save className="w-4 h-4" />
              Save Settings
            </button>
          </div>
        </form>
      </SectionCard>
    </div>
  );
}
