"""健康检查与认证基础接口测试。"""


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_first_account_becomes_admin_and_me(client, register, auth_headers):
    user = register("admin", "admin")
    assert user["role"] == "admin"

    headers = auth_headers("admin")
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == "admin"
    assert response.json()["role"] == "admin"


def test_designer_registration_and_login(client, register, auth_headers):
    register("admin", "admin")
    register("alice", "designer")
    register("bob", "pattern_maker")

    designer = auth_headers("alice")
    assert client.get("/api/v1/auth/me", headers=designer).json()["role"] == "designer"

    maker = auth_headers("bob")
    assert client.get("/api/v1/auth/me", headers=maker).json()["role"] == "pattern_maker"


def test_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/projects").status_code == 401
    assert (
        client.get(
            "/api/v1/projects", headers={"Authorization": "Bearer invalid-token"}
        ).status_code
        == 401
    )
