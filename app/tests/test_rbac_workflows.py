def _login(client, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_admin_cannot_approve_own_leave_but_second_admin_can(client):
    admin1_h = {"Authorization": f"Bearer {_login(client, 'admin@hrmslite.io', 'Admin@123').json()['data']['access_token']}"}

    # Create a second Admin account
    u2 = client.post(
        "/api/v1/users",
        json={
            "email": "admin2@hrmslite.io",
            "password": "Admin2@123",
            "name": "Second Admin",
            "role": "ADMIN",
            "employee_id": "EMP002",
        },
        headers=admin1_h,
    )
    assert u2.status_code == 201
    admin2_h = {"Authorization": f"Bearer {_login(client, 'admin2@hrmslite.io', 'Admin2@123').json()['data']['access_token']}"}

    # Admin1 applies for leave
    lv = client.post(
        "/api/v1/leaves",
        json={
            "leave_type": "SICK",
            "start_date": "2026-12-22",
            "end_date": "2026-12-23",
            "reason": "Medical checkup",
        },
        headers=admin1_h,
    )
    assert lv.status_code == 201
    leave_id = lv.json()["data"]["id"]

    # Admin1 cannot approve or reject own leave
    self_app = client.patch(f"/api/v1/leaves/{leave_id}/approve", json={}, headers=admin1_h)
    assert self_app.status_code == 403
    self_rej = client.patch(f"/api/v1/leaves/{leave_id}/reject", json={}, headers=admin1_h)
    assert self_rej.status_code == 403

    # Second Admin CAN approve Admin1's leave
    other_app = client.patch(f"/api/v1/leaves/{leave_id}/approve", json={}, headers=admin2_h)
    assert other_app.status_code == 200
    assert other_app.json()["data"]["status"] == "APPROVED"


def test_hr_cannot_approve_own_or_other_hr_leave_only_admin_can(client):
    admin_h = {"Authorization": f"Bearer {_login(client, 'admin@hrmslite.io', 'Admin@123').json()['data']['access_token']}"}
    hr1_h = {"Authorization": f"Bearer {_login(client, 'hr@hrmslite.io', 'Hr@123').json()['data']['access_token']}"}

    # Admin creates a second HR user
    client.post(
        "/api/v1/users",
        json={
            "email": "hr2@hrmslite.io",
            "password": "Hr2@123",
            "name": "Second HR",
            "role": "HR",
            "employee_id": "EMP005",
        },
        headers=admin_h,
    )
    hr2_h = {"Authorization": f"Bearer {_login(client, 'hr2@hrmslite.io', 'Hr2@123').json()['data']['access_token']}"}

    # HR1 applies for leave
    lv = client.post(
        "/api/v1/leaves",
        json={
            "leave_type": "CASUAL",
            "start_date": "2026-12-24",
            "end_date": "2026-12-24",
            "reason": "Personal",
        },
        headers=hr1_h,
    )
    assert lv.status_code == 201
    leave_id = lv.json()["data"]["id"]

    # HR1 cannot self-approve, HR2 cannot approve HR1
    assert client.patch(f"/api/v1/leaves/{leave_id}/approve", json={}, headers=hr1_h).status_code == 403
    assert client.patch(f"/api/v1/leaves/{leave_id}/approve", json={}, headers=hr2_h).status_code == 403

    # Admin CAN approve HR1's leave
    ok = client.patch(f"/api/v1/leaves/{leave_id}/approve", json={}, headers=admin_h)
    assert ok.status_code == 200
    assert ok.json()["data"]["status"] == "APPROVED"


def test_employee_cancel_leave_and_no_privilege_escalation(client):
    emp_h = {"Authorization": f"Bearer {_login(client, 'rahul@hrmslite.io', 'Employee@123').json()['data']['access_token']}"}

    # Employee cannot approve leaves
    lv = client.post(
        "/api/v1/leaves",
        json={
            "leave_type": "CASUAL",
            "start_date": "2026-12-28",
            "end_date": "2026-12-29",
            "reason": "Trip",
        },
        headers=emp_h,
    )
    assert lv.status_code == 201
    leave_id = lv.json()["data"]["id"]

    assert client.patch(f"/api/v1/leaves/{leave_id}/approve", json={}, headers=emp_h).status_code == 403

    # Employee can cancel own pending leave
    cancelled = client.patch(f"/api/v1/leaves/{leave_id}/cancel", headers=emp_h)
    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["status"] == "CANCELLED"

    # Attempting privilege escalation via profile update keeps role EMPLOYEE
    prof = client.patch(
        "/api/v1/auth/me",
        json={"name": "Rahul S", "role": "ADMIN"},
        headers=emp_h,
    )
    assert prof.status_code == 200
    assert prof.json()["data"]["role"] == "EMPLOYEE"
    assert prof.json()["data"]["name"] == "Rahul S"


def test_open_registration_with_role_and_login(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Neha Kapoor",
            "email": "neha.kapoor@company.com",
            "password": "NehaPassword123",
            "role": "HR",
            "department": "People Ops",
        },
    )
    assert reg.status_code == 201
    data = reg.json()["data"]
    assert data["user"]["role"] == "HR"
    assert data["access_token"]

    # Duplicate email fails with 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Neha Duplicate",
            "email": "neha.kapoor@company.com",
            "password": "NehaPassword123",
            "role": "EMPLOYEE",
        },
    )
    assert dup.status_code == 409

    # Newly registered user can sign in with their own credentials
    login_res = _login(client, "neha.kapoor@company.com", "NehaPassword123")
    assert login_res.status_code == 200
    assert login_res.json()["data"]["user"]["name"] == "Neha Kapoor"
