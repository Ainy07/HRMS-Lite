import { useState } from "react";
import { Mail, Building2, BadgeCheck, ShieldCheck, Save } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../context/AuthContext";
import SectionCard from "../components/ui/SectionCard";

export default function ProfilePage() {
  const { user, updateUserLocal } = useAuth();
  const [name, setName] = useState(user?.name || "");
  const [savedMsg, setSavedMsg] = useState("");

  if (!user) return null;

  const handleSave = async (e) => {
    e.preventDefault();
    setSavedMsg("");
    try {
      const res = await api.patch("/auth/me", { name });
      if (res.data?.data) {
        updateUserLocal(res.data.data);
      }
      setSavedMsg("Profile updated.");
    } catch {
      setSavedMsg("Failed to update profile.");
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          My Profile
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Account identity, role permissions, and permitted personal details
        </p>
      </div>

      <SectionCard>
        <div className="flex flex-col sm:flex-row sm:items-center gap-5">
          <div className="w-16 h-16 rounded-2xl bg-indigo-600 text-white text-xl font-bold flex items-center justify-center shrink-0">
            {user.avatarInitials}
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-2.5 flex-wrap">
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                {user.name}
              </h2>
              <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                {user.role}
              </span>
            </div>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {user.designation || "Team Member"} · {user.department || "General"}
            </p>
          </div>
        </div>

        <div className="mt-6 pt-6 border-t border-slate-100 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center gap-3">
            <Mail className="w-4 h-4 text-indigo-600 shrink-0" />
            <div>
              <div className="text-xs text-slate-500 dark:text-slate-400">Work Email</div>
              <div className="text-sm font-medium text-slate-900 dark:text-white">{user.email}</div>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center gap-3">
            <BadgeCheck className="w-4 h-4 text-teal-600 shrink-0" />
            <div>
              <div className="text-xs text-slate-500 dark:text-slate-400">Employee Code</div>
              <div className="text-sm font-medium text-slate-900 dark:text-white">{user.employee_id || "—"}</div>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center gap-3">
            <Building2 className="w-4 h-4 text-indigo-600 shrink-0" />
            <div>
              <div className="text-xs text-slate-500 dark:text-slate-400">Department</div>
              <div className="text-sm font-medium text-slate-900 dark:text-white">{user.department || "—"}</div>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center gap-3">
            <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0" />
            <div>
              <div className="text-xs text-slate-500 dark:text-slate-400">Access Level</div>
              <div className="text-sm font-medium text-slate-900 dark:text-white">{user.role}</div>
            </div>
          </div>
        </div>

        <form onSubmit={handleSave} className="mt-6 pt-6 border-t border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-end gap-3">
          <div className="flex-1 max-w-sm">
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
              Display Name
            </label>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full h-10 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
            />
          </div>
          <button
            type="submit"
            className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium inline-flex items-center gap-2 cursor-pointer"
          >
            <Save className="w-4 h-4" />
            Update Name
          </button>
          {savedMsg && <span className="text-xs font-medium text-teal-600">{savedMsg}</span>}
        </form>
      </SectionCard>
    </div>
  );
}
