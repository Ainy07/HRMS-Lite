def _login(client, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_idempotent_checkin_checkout_and_ownership(client):
    emp_token = _login(client, "rahul@hrmslite.io", "Employee@123").json()["data"]["access_token"]
    hr_token = _login(client, "hr@hrmslite.io", "Hr@123").json()["data"]["access_token"]
    emp_h = {"Authorization": f"Bearer {emp_token}"}
    hr_h = {"Authorization": f"Bearer {hr_token}"}

    # First and second check-in return the same record (idempotent)
    c1 = client.post("/api/v1/attendance/check-in", json={}, headers=emp_h)
    c2 = client.post("/api/v1/attendance/check-in", json={}, headers=emp_h)
    assert c1.status_code == 200
    assert c2.status_code == 200
    assert c1.json()["data"]["id"] == c2.json()["data"]["id"]

    # Check-out works and is idempotent
    o1 = client.post("/api/v1/attendance/check-out", json={}, headers=emp_h)
    o2 = client.post("/api/v1/attendance/check-out", json={}, headers=emp_h)
    assert o1.status_code == 200
    assert o1.json()["data"]["check_out"] is not None
    assert o2.json()["data"]["check_out"] == o1.json()["data"]["check_out"]

    # HR marks attendance for another employee; Employee still only sees own records
    client.post(
        "/api/v1/attendance/mark",
        json={"employee_id": "EMP999", "date": "2026-12-06", "status": "PRESENT"},
        headers=hr_h,
    )
    emp_list = client.get("/api/v1/attendance", headers=emp_h).json()["data"]
    assert all(r["employee_id"] == "EMP012" for r in emp_list)


def test_attendance_correction_flow(client):
    emp_token = _login(client, "rahul@hrmslite.io", "Employee@123").json()["data"]["access_token"]
    hr_token = _login(client, "hr@hrmslite.io", "Hr@123").json()["data"]["access_token"]
    emp_h = {"Authorization": f"Bearer {emp_token}"}
    hr_h = {"Authorization": f"Bearer {hr_token}"}

    req = client.post(
        "/api/v1/attendance/corrections",
        json={"date": "2026-12-05", "requested_status": "PRESENT", "reason": "Forgot punch"},
        headers=emp_h,
    )
    assert req.status_code == 201
    corr_id = req.json()["data"]["id"]

    rev = client.patch(
        f"/api/v1/attendance/corrections/{corr_id}",
        json={"status": "APPROVED"},
        headers=hr_h,
    )
    assert rev.status_code == 200
    assert rev.json()["data"]["status"] == "APPROVED"


def test_leave_apply_overlap_and_approval_deducts_balance(client):
    emp_token = _login(client, "rahul@hrmslite.io", "Employee@123").json()["data"]["access_token"]
    hr_token = _login(client, "hr@hrmslite.io", "Hr@123").json()["data"]["access_token"]
    emp_h = {"Authorization": f"Bearer {emp_token}"}
    hr_h = {"Authorization": f"Bearer {hr_token}"}

    # Apply 2 days of CASUAL leave
    res = client.post(
        "/api/v1/leaves",
        json={
            "leave_type": "CASUAL",
            "start_date": "2026-12-10",
            "end_date": "2026-12-11",
            "reason": "Family event",
        },
        headers=emp_h,
    )
    assert res.status_code == 201
    leave_id = res.json()["data"]["id"]
    assert res.json()["data"]["total_days"] == 2

    # Balance is NOT deducted yet while PENDING
    bals_before = client.get("/api/v1/leaves/balances", headers=emp_h).json()["data"]
    casual_before = next(b for b in bals_before if b["leave_type"] == "CASUAL")
    assert casual_before["available"] == 12

    # Overlapping leave returns 409
    overlap = client.post(
        "/api/v1/leaves",
        json={
            "leave_type": "CASUAL",
            "start_date": "2026-12-11",
            "end_date": "2026-12-12",
            "reason": "Overlap",
        },
        headers=emp_h,
    )
    assert overlap.status_code == 409

    # HR approves leave -> balance deducted by 2
    app_res = client.patch(f"/api/v1/leaves/{leave_id}/approve", json={}, headers=hr_h)
    assert app_res.status_code == 200
    assert app_res.json()["data"]["status"] == "APPROVED"

    bals_after = client.get("/api/v1/leaves/balances", headers=emp_h).json()["data"]
    casual_after = next(b for b in bals_after if b["leave_type"] == "CASUAL")
    assert casual_after["used"] == 2
    assert casual_after["available"] == 10


def test_shifts_and_holidays_rbac(client):
    emp_token = _login(client, "rahul@hrmslite.io", "Employee@123").json()["data"]["access_token"]
    hr_token = _login(client, "hr@hrmslite.io", "Hr@123").json()["data"]["access_token"]
    emp_h = {"Authorization": f"Bearer {emp_token}"}
    hr_h = {"Authorization": f"Bearer {hr_token}"}

    # Employee can view
    assert client.get("/api/v1/shifts", headers=emp_h).status_code == 200
    assert client.get("/api/v1/holidays", headers=emp_h).status_code == 200

    # Employee cannot create
    assert (
        client.post(
            "/api/v1/shifts",
            json={"name": "Night", "start_time": "22:00", "end_time": "06:00"},
            headers=emp_h,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/holidays",
            json={"name": "Test Holiday", "date": "2026-12-31"},
            headers=emp_h,
        ).status_code
        == 403
    )

    # HR can create
    assert (
        client.post(
            "/api/v1/holidays",
            json={"name": "Test Holiday", "date": "2026-12-31"},
            headers=hr_h,
        ).status_code
        == 201
    )
