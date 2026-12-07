def _login(client, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_dashboard_overview_by_role(client):
    admin_h = {"Authorization": f"Bearer {_login(client, 'admin@hrmslite.io', 'Admin@123').json()['data']['access_token']}"}
    emp_h = {"Authorization": f"Bearer {_login(client, 'rahul@hrmslite.io', 'Employee@123').json()['data']['access_token']}"}

    a_res = client.get("/api/v1/dashboard/overview", headers=admin_h)
    assert a_res.status_code == 200
    assert "total_employees" in a_res.json()["data"]

    e_res = client.get("/api/v1/dashboard/overview", headers=emp_h)
    assert e_res.status_code == 200
    assert "attendance_rate" in e_res.json()["data"]


def test_reports_csv_export_and_rbac(client):
    emp_h = {"Authorization": f"Bearer {_login(client, 'rahul@hrmslite.io', 'Employee@123').json()['data']['access_token']}"}
    hr_h = {"Authorization": f"Bearer {_login(client, 'hr@hrmslite.io', 'Hr@123').json()['data']['access_token']}"}

    client.post("/api/v1/attendance/check-in", json={}, headers=emp_h)

    csv_res = client.get("/api/v1/reports/attendance?format=csv", headers=emp_h)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "employee_id,date,status" in csv_res.text

    # Department report restricted to Admin/HR
    assert client.get("/api/v1/reports/departments", headers=emp_h).status_code == 403
    assert client.get("/api/v1/reports/departments", headers=hr_h).status_code == 200


def test_notifications_audit_logs_and_settings_rbac(client):
    admin_h = {"Authorization": f"Bearer {_login(client, 'admin@hrmslite.io', 'Admin@123').json()['data']['access_token']}"}
    hr_h = {"Authorization": f"Bearer {_login(client, 'hr@hrmslite.io', 'Hr@123').json()['data']['access_token']}"}
    emp_h = {"Authorization": f"Bearer {_login(client, 'rahul@hrmslite.io', 'Employee@123').json()['data']['access_token']}"}

    # Employee applies for leave -> HR approves -> employee receives notification + audit logged
    lv = client.post(
        "/api/v1/leaves",
        json={
            "leave_type": "CASUAL",
            "start_date": "2026-12-20",
            "end_date": "2026-12-20",
            "reason": "Personal",
        },
        headers=emp_h,
    ).json()["data"]
    client.patch(f"/api/v1/leaves/{lv['id']}/approve", json={}, headers=hr_h)

    notifs = client.get("/api/v1/notifications", headers=emp_h).json()["data"]
    assert len(notifs) >= 1
    assert any(n["title"] == "Leave Approved" for n in notifs)

    # Mark read
    r = client.patch(f"/api/v1/notifications/{notifs[0]['id']}/read", headers=emp_h)
    assert r.status_code == 200
    assert r.json()["data"]["read_at"] is not None

    # Audit logs & settings are Admin-only
    assert client.get("/api/v1/audit-logs", headers=hr_h).status_code == 403
    assert client.get("/api/v1/settings", headers=hr_h).status_code == 403

    audits = client.get("/api/v1/audit-logs", headers=admin_h)
    assert audits.status_code == 200
    assert len(audits.json()["data"]) >= 1

    upd = client.patch(
        "/api/v1/settings",
        json={"company_name": "HRMS Lite Global", "grace_period_minutes": 10},
        headers=admin_h,
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["company_name"] == "HRMS Lite Global"
