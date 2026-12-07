def _login(client, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_login_and_no_password_hash_leak(client):
    res = _login(client, "admin@hrmslite.io", "Admin@123")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    data = body["data"]
    assert "access_token" in data
    assert data["user"]["role"] == "ADMIN"
    assert "password_hash" not in data["user"]
    assert "hrms_refresh_token" in res.cookies


def test_invalid_login_returns_401(client):
    res = _login(client, "admin@hrmslite.io", "WrongPassword")
    assert res.status_code == 401


def test_refresh_token_rotation_revokes_previous_token(client):
    login_res = _login(client, "hr@hrmslite.io", "Hr@123")
    assert login_res.status_code == 200
    first_cookie = login_res.cookies.get("hrms_refresh_token")
    assert first_cookie

    # First refresh succeeds and rotates token
    refresh_res = client.post("/api/v1/auth/refresh", json={"refresh_token": first_cookie})
    assert refresh_res.status_code == 200
    assert refresh_res.json()["data"]["access_token"]

    # Reusing the old refresh token (with cookie jar cleared) must fail
    client.cookies.clear()
    replay_res = client.post("/api/v1/auth/refresh", json={"refresh_token": first_cookie})
    assert replay_res.status_code == 401


def test_rbac_employee_blocked_from_admin_and_hr_routes(client):
    emp_token = _login(client, "rahul@hrmslite.io", "Employee@123").json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {emp_token}"}

    assert client.get("/api/v1/employees", headers=headers).status_code == 403
    assert client.get("/api/v1/users", headers=headers).status_code == 403
    assert client.post(
        "/api/v1/departments",
        json={"name": "Sales", "code": "SLS"},
        headers=headers,
    ).status_code == 403


def test_rbac_hr_blocked_from_user_management(client):
    hr_token = _login(client, "hr@hrmslite.io", "Hr@123").json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {hr_token}"}

    assert client.get("/api/v1/users", headers=headers).status_code == 403
    assert client.post(
        "/api/v1/users",
        json={
            "email": "new@hrmslite.io",
            "password": "Password123",
            "name": "New HR",
            "role": "HR",
        },
        headers=headers,
    ).status_code == 403


def test_employee_crud_duplicate_and_ownership_and_soft_delete(client):
    hr_token = _login(client, "hr@hrmslite.io", "Hr@123").json()["data"]["access_token"]
    hr_headers = {"Authorization": f"Bearer {hr_token}"}

    # Create Rahul's employee profile (EMP012) and another employee (EMP999)
    r1 = client.post(
        "/api/v1/employees",
        json={
            "employee_code": "EMP012",
            "full_name": "Rahul Sharma",
            "email": "rahul@hrmslite.io",
            "department": "Engineering",
        },
        headers=hr_headers,
    )
    assert r1.status_code == 201
    rahul_id = r1.json()["data"]["id"]

    # Duplicate code returns 409 Conflict
    dup = client.post(
        "/api/v1/employees",
        json={
            "employee_code": "EMP012",
            "full_name": "Duplicate",
            "email": "dup@hrmslite.io",
            "department": "Engineering",
        },
        headers=hr_headers,
    )
    assert dup.status_code == 409

    r2 = client.post(
        "/api/v1/employees",
        json={
            "employee_code": "EMP999",
            "full_name": "Other Employee",
            "email": "other@hrmslite.io",
            "department": "Finance",
        },
        headers=hr_headers,
    )
    assert r2.status_code == 201
    other_id = r2.json()["data"]["id"]

    # Employee can view own record, but gets 403 on other employee
    emp_token = _login(client, "rahul@hrmslite.io", "Employee@123").json()["data"]["access_token"]
    emp_headers = {"Authorization": f"Bearer {emp_token}"}
    assert client.get(f"/api/v1/employees/{rahul_id}", headers=emp_headers).status_code == 200
    assert client.get(f"/api/v1/employees/{other_id}", headers=emp_headers).status_code == 403

    # Soft delete sets status INACTIVE
    deact = client.patch(
        f"/api/v1/employees/{other_id}/status",
        json={"status": "INACTIVE"},
        headers=hr_headers,
    )
    assert deact.status_code == 200
    assert deact.json()["data"]["status"] == "INACTIVE"
