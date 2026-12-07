# HRMS Lite — Role-Based Workforce & HR Management System

A full-stack, role-based **Human Resource Management System (HRMS)** built with **React 19 + Vite + Tailwind CSS** on the frontend and a **FastAPI Modular Monolith + MongoDB (PyMongo Async)** on the backend.

## Live Links

- **Live Frontend (Vercel):** https://hrms-lite-6lxp.vercel.app
- **Live Backend API (Railway):** https://hrms-lite-production-fa7e.up.railway.app
- **Live API Docs (Swagger):** https://hrms-lite-production-fa7e.up.railway.app/docs
- **GitHub Repository:** https://github.com/Ainy07/HRMS-Lite

---

## Architecture Overview

```mermaid
flowchart LR
  UI["React 19 + Vite (Premium Light + Dark UI)"] -->|JWT Bearer + HttpOnly Refresh Cookie| API["FastAPI Modular Monolith (/api/v1)"]
  API --> MW["Request-ID Logging & Global Error Handlers"]
  API --> Auth["Auth & RBAC (Argon2 + PyJWT + Ownership)"]
  API --> Core["Users / Employees / Departments"]
  API --> Ops["Attendance / Leaves / Shifts / Holidays"]
  API --> Insights["Dashboard / Reports CSV / Notifications / Audit Logs / Settings"]
  API --> DB["MongoDB (AsyncMongoClient + Indexes)"]
```

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, Vite, Tailwind CSS v4, React Router, Lucide Icons, Recharts, Axios |
| **Backend** | FastAPI, Pydantic v2, PyMongo (`AsyncMongoClient`), Argon2 (`argon2-cffi`), PyJWT |
| **Database** | MongoDB (with unique & query indexes) |
| **Testing** | Pytest + HTTPX (`TestClient`), ESLint, Vite Production Build |
| **CI/CD & Hosting** | GitHub Actions, Vercel (Frontend), Railway (Backend) |

---

## Complete Feature Modules (10 Modules)

1. **Authentication & Open Registration (`/login`)**:
   - **Sign In** and **Create Account** tabs so any user can register with their own name, email, password, department, and role (`ADMIN`, `HR`, `EMPLOYEE`) or log in with existing credentials.
   - Short-lived JWT access tokens + `HttpOnly` refresh token cookie with rotation and revocation (`refresh_token_version`), Argon2 password hashing, and sliding-window login rate limiting (`429`).
2. **Role-Specific Dashboards (`/dashboard`)**:
   - **Admin Dashboard**: Total employees, active HR users, today's/all-time attendance chart, department distribution donut chart, pending approvals, and recent audit activity.
   - **HR Dashboard**: Active employees, pending **Employee** leave approval queue, today's attendance exceptions (`LATE` / `ABSENT`), and department overview.
   - **Employee Dashboard**: Self-service **Check In / Check Out**, attendance rate, leave balances (`CASUAL`, `SICK`, `EARNED`), recent attendance log, and upcoming holidays.
3. **Employee Management (`/employees`)**:
   - Searchable employee directory, Add Employee modal, and soft deactivation (`ACTIVE` / `INACTIVE`).
4. **Department Management (`/departments`)**:
   - Create, **Edit**, and **Delete** departments with active employee strength counts.
5. **Attendance Management (`/attendance`)**:
   - Idempotent self-service Check-In / Check-Out, late-minute calculation, HR manual attendance marking, and Employee attendance correction requests with HR/Admin approval.
6. **Leave Management (`/leaves`)**:
   - Leave balance cards (`CASUAL`, `SICK`, `EARNED`), overlapping-date validation (`409`), leave cancellation (`CANCELLED`), and atomic balance deduction on approval.
   - **Strict Approval Hierarchy**:
     - `EMPLOYEE` leaves → reviewed by `HR` or `ADMIN` (different user).
     - `HR` leaves → reviewed by `ADMIN` only.
     - `ADMIN` leaves → reviewed by **another `ADMIN`** only.
     - **Self-approval is strictly blocked (`403 Forbidden`)** in both backend and UI.
7. **Shifts & Holidays (`/shifts-holidays`)**:
   - Work shift timings with grace periods and company holiday calendar (Admin/HR manage; Employee view-only).
8. **Reports & Analytics (`/reports`)**:
   - Attendance, leave utilization, and department headcount reports with authenticated **CSV export**.
9. **Notifications & User Management (`/users`)**:
   - In-app notification bell with unread counter and mark-all-read.
   - Admin-only User Management: Create, **Edit** (name, role, employee code, optional password reset), **Activate/Deactivate**, and **Delete** user accounts (self-delete blocked).
10. **Audit Logs & Company Settings (`/audit-logs`, `/settings`, `/profile`)**:
    - Append-only audit trail for user, employee, department, leave, and settings actions.
    - Configurable company name, timezone, shift start time, grace period, and leave quotas.
    - Self-service profile name update (`PATCH /api/v1/auth/me`) without privilege escalation.

---

## Role-Based Access Control (RBAC)

| Capability | Admin | HR | Employee |
| :--- | :---: | :---: | :---: |
| Role-specific Dashboard | ✓ | ✓ | ✓ |
| Manage Employees & Departments | ✓ | ✓ | — |
| Mark / Correct Any Attendance | ✓ | ✓ | — |
| Self Check-In / Check-Out & Own History | ✓ | ✓ | ✓ |
| Apply & Cancel Own Leave | ✓ | ✓ | ✓ |
| Approve Employee Leaves | ✓ | ✓ | — |
| Approve HR / Other Admin Leaves | ✓ *(not own)* | — | — |
| User Management, Audit Logs, Settings | ✓ | — | — |

---

## API Endpoints (`/api/v1`)

| Module | Endpoints |
| :--- | :--- |
| **Auth** | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `PATCH /auth/me` |
| **Dashboard** | `GET /dashboard/overview` |
| **Users** | `GET /users`, `POST /users`, `PATCH /users/{id}`, `PATCH /users/{id}/status`, `DELETE /users/{id}` |
| **Employees** | `GET /employees`, `POST /employees`, `GET /employees/{id}`, `PATCH /employees/{id}`, `PATCH /employees/{id}/status` |
| **Departments** | `GET /departments`, `POST /departments`, `PATCH /departments/{id}`, `DELETE /departments/{id}` |
| **Attendance** | `POST /attendance/check-in`, `POST /attendance/check-out`, `POST /attendance/mark`, `GET /attendance`, `GET /attendance/summary`, `POST/GET /attendance/corrections`, `PATCH /attendance/corrections/{id}` |
| **Leaves** | `GET /leaves/balances`, `POST /leaves`, `GET /leaves`, `PATCH /leaves/{id}/approve`, `PATCH /leaves/{id}/reject`, `PATCH /leaves/{id}/cancel` |
| **Shifts & Holidays** | `GET/POST /shifts`, `POST /shifts/assign`, `GET/POST /holidays`, `DELETE /holidays/{id}` |
| **Reports** | `GET /reports/attendance?format=json\|csv`, `GET /reports/leaves?format=json\|csv`, `GET /reports/departments` |
| **Notifications, Audit, Settings** | `GET /notifications`, `PATCH /notifications/{id}/read`, `PATCH /notifications/read-all`, `GET /audit-logs`, `GET/PATCH /settings` |

Interactive Swagger documentation is available at `/docs`.

---

## Local Development

### 1. Environment Variables (`.env` is gitignored)

Copy `.env.example` to `.env` for the backend:
```env
MONGO_URL=mongodb+srv://<user>:<password>@<cluster>/hrms
MONGO_DB_NAME=hrms
JWT_SECRET_KEY=replace-with-a-strong-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
COOKIE_SECURE=false
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

For local frontend development, create `.env.local` (also gitignored):
```env
VITE_API_URL=http://localhost:8000
```

> **Security Note:** `.env`, `.env.*`, `venv/`, and `__pycache__/` are excluded in `.gitignore`. Never commit real database URLs or JWT secrets to Git.

### 2. Run Backend & Frontend

```powershell
# Backend
.\venv\Scripts\uvicorn.exe main:app --reload --port 8000

# Frontend (in a second terminal)
npm install
npm run dev
```

### 3. Optional Seeded Accounts

On startup, if missing, the backend seeds 3 sample accounts for convenience (or you can register your own via **Create Account**):
- **Admin**: `admin@hrmslite.io` / `Admin@123`
- **HR**: `hr@hrmslite.io` / `Hr@123`
- **Employee**: `rahul@hrmslite.io` / `Employee@123`

---

## Testing & CI/CD

```powershell
# Backend Pytest suite (19 tests)
.\venv\Scripts\python.exe -m pytest -v app/tests/

# Frontend Lint & Production Build
npm run lint
npm run build
```

- **CI/CD**: [.github/workflows/ci.yml](.github/workflows/ci.yml) runs backend `pytest` and frontend `npm run lint` + `npm run build` automatically on every push and pull request to `main` on GitHub.
- **Vercel**: [vercel.json](vercel.json) configures SPA rewrites (`/(.*) -> /index.html`). Set `VITE_API_URL` in Vercel project settings.
- **Railway**: [Procfile](Procfile) runs `uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}`. Configure `MONGO_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, and `COOKIE_SECURE=true` in Railway.
