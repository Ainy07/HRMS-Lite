import { Layers } from "lucide-react";
import { ROLES, useAuth } from "../context/AuthContext";

export default function ModulePlaceholderPage({
  title,
  description,
  phase,
  highlights = [],
  employeeNote,
}) {
  const { user } = useAuth();

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 mb-2">
            {phase}
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            {title}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {description}
          </p>
        </div>
      </div>

      {user?.role === ROLES.EMPLOYEE && employeeNote && (
        <div className="px-4 py-3 rounded-xl bg-teal-50 dark:bg-teal-950/40 border border-teal-200/80 dark:border-teal-800 text-xs font-medium text-teal-800 dark:text-teal-300">
          Employee Scope: {employeeNote}
        </div>
      )}

      <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-8 shadow-2xs">
        <div className="w-12 h-12 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 flex items-center justify-center mb-4">
          <Layers className="w-6 h-6" />
        </div>
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Module Blueprint Ready
        </h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1 max-w-2xl">
          This route is wired into the role-based navigation shell and guarded by RBAC. Full API integration and workflows will be implemented in {phase}.
        </p>

        {highlights.length > 0 && (
          <ul className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-2.5 max-w-2xl">
            {highlights.map((item) => (
              <li
                key={item}
                className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-300 px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-indigo-600 shrink-0" />
                {item}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
