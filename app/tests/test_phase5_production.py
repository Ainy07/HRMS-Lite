from app.core.security import _LOGIN_ATTEMPTS, RATE_LIMIT_MAX


def test_request_id_header_and_validation_envelope(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert "x-request-id" in res.headers

    bad = client.post("/api/v1/auth/login", json={"email": "not-an-email", "password": ""})
    assert bad.status_code == 422
    body = bad.json()
    assert body["success"] is False
    assert body["message"] == "Validation error"
    assert body["request_id"]


def test_login_rate_limiting_returns_429(client):
    _LOGIN_ATTEMPTS.clear()
    email = "ratelimit@hrmslite.io"
    for _ in range(RATE_LIMIT_MAX):
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "bad"})
        assert res.status_code == 401

    blocked = client.post("/api/v1/auth/login", json={"email": email, "password": "bad"})
    assert blocked.status_code == 429
    _LOGIN_ATTEMPTS.clear()
