import { useState } from "react";
import { Plus, Search, Trash2, Users } from "lucide-react";
import { api } from "../api";
import AddEmployeeModal from "./AddEmployeeModal";

const EMPTY_FORM = { employee_id: "", full_name: "", email: "", department: "" };

function getInitials(name = "") {
  return name.split(" ").map((w) => w[0]).join("").toUpperCase().slice(0, 2);
}

export default function EmployeeList({ employees = [], onRefresh, externalSearch = "" }) {
  const [searchQuery, setSearchQuery] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [empForm, setEmpForm] = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");

  const effectiveQuery = (searchQuery || externalSearch).trim().toLowerCase();

  const filtered = employees.filter((emp) => {
    if (!effectiveQuery) return true;
    return (
      emp.full_name.toLowerCase().includes(effectiveQuery) ||
      emp.department.toLowerCase().includes(effectiveQuery) ||
      emp.employee_id.toLowerCase().includes(effectiveQuery) ||
      emp.email.toLowerCase().includes(effectiveQuery)
    );
  });

  const handleAddEmployee = async () => {
    if (!Object.values(empForm).every(Boolean)) {
      setFormError("All fields are required.");
      return;
    }
    setFormError("");
    setSubmitting(true);
    try {
      await api.post("/employees", {
        employee_code: empForm.employee_id,
        full_name: empForm.full_name,
        email: empForm.email,
        department: empForm.department,
      });
      setEmpForm(EMPTY_FORM);
      setShowModal(false);
      onRefresh();
    } catch (err) {
      const msg = err.response?.data?.detail || "Failed to add employee.";
      setFormError(typeof msg === "string" ? msg : JSON.stringify(msg));
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleStatus = async (emp) => {
    const nextStatus = emp.status === "INACTIVE" ? "ACTIVE" : "INACTIVE";
    try {
      await api.patch(`/employees/${emp.id}/status`, { status: nextStatus });
      onRefresh();
    } catch (err) {
      console.error("Status update failed", err);
    }
  };

  const closeModal = () => {
    setShowModal(false);
    setEmpForm(EMPTY_FORM);
    setFormError("");
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Employee Directory
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Manage your workforce — add, search, and maintain employee records
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowModal(true)}
          className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium inline-flex items-center gap-2 shadow-xs self-start sm:self-auto cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          Add Employee
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl shadow-2xs overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <span className="text-sm font-semibold text-slate-900 dark:text-white">
              All Employees
            </span>
            <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
              {filtered.length}
            </span>
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              className="w-full h-10 pl-10 pr-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500"
              placeholder="Search by name, ID, dept…"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="bg-slate-50/70 dark:bg-slate-800/50 border-b border-slate-100 dark:border-slate-800 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                <th className="px-5 py-3.5">Employee</th>
                <th className="px-5 py-3.5">Employee ID</th>
                <th className="px-5 py-3.5">Department</th>
                <th className="px-5 py-3.5">Email</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-12 text-center">
                    <div className="w-11 h-11 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-400 flex items-center justify-center mx-auto mb-3">
                      <Users className="w-5 h-5" />
                    </div>
                    <p className="text-sm font-semibold text-slate-900 dark:text-white">
                      {effectiveQuery ? "No employees match your search" : "No employees yet"}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                      {effectiveQuery ? "Try a different keyword" : "Add your first employee to get started"}
                    </p>
                  </td>
                </tr>
              ) : (
                filtered.map((emp) => (
                  <tr key={emp.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                    <td className="px-5 py-3.5">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 text-xs font-bold flex items-center justify-center shrink-0">
                          {getInitials(emp.full_name)}
                        </div>
                        <div>
                          <div className="font-semibold text-slate-900 dark:text-white">
                            {emp.full_name}
                          </div>
                          <div className="text-xs text-slate-500 dark:text-slate-400">
                            {emp.email}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-600 dark:text-slate-300">
                      {emp.employee_id}
                    </td>
                    <td className="px-5 py-3.5">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300">
                        {emp.department}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 dark:text-slate-300">
                      {emp.email}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleToggleStatus(emp)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-red-600 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-950/40 transition-colors cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        {emp.status === "INACTIVE" ? "Activate" : "Deactivate"}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showModal && (
        <AddEmployeeModal
          onClose={closeModal}
          onSubmit={handleAddEmployee}
          form={empForm}
          setForm={setEmpForm}
          submitting={submitting}
          error={formError}
        />
      )}
    </div>
  );
}
