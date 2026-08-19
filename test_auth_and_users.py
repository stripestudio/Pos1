def _signup(client, phone="0712345678"):
    return client.post("/api/v1/auth/signup", json={
        "business_name": "Test Duka",
        "owner_name": "Nomad Owner",
        "owner_phone": phone,
        "owner_password": "supersecret123",
    })


def test_signup_creates_business_and_owner(client):
    resp = _signup(client)
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test Duka"


def test_login_with_correct_credentials(client):
    _signup(client)
    resp = client.post("/api/v1/auth/login", json={"phone": "0712345678", "password": "supersecret123"})
    assert resp.status_code == 200
    body = resp.json()
    assert "access_token" in body and "refresh_token" in body


def test_login_with_wrong_password_fails(client):
    _signup(client)
    resp = client.post("/api/v1/auth/login", json={"phone": "0712345678", "password": "wrongpass"})
    assert resp.status_code == 401


def test_cashier_cannot_create_staff_user(client):
    _signup(client)
    login = client.post("/api/v1/auth/login", json={"phone": "0712345678", "password": "supersecret123"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    # owner creates a cashier
    resp = client.post("/api/v1/users", headers=headers, json={
        "name": "Cashier Jane", "phone": "0798765432", "password": "cashierpass1", "role": "cashier",
    })
    assert resp.status_code == 201

    # cashier logs in and tries to create another user -> must be forbidden
    cashier_login = client.post("/api/v1/auth/login", json={"phone": "0798765432", "password": "cashierpass1"}).json()
    cashier_headers = {"Authorization": f"Bearer {cashier_login['access_token']}"}
    resp2 = client.post("/api/v1/users", headers=cashier_headers, json={
        "name": "Should Fail", "phone": "0700000001", "password": "irrelevant1", "role": "cashier",
    })
    assert resp2.status_code == 403


def test_duplicate_phone_signup_rejected(client):
    _signup(client)
    resp = _signup(client)
    assert resp.status_code == 400
