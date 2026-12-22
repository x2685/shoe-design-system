"""管理员用户管理接口测试。"""

PASSWORD = "pass1234"


def _seed(register, auth_headers):
    users = {
        "admin": register("admin", "admin"),
        "designer": register("alice", "designer"),
        "maker": register("bob", "pattern_maker"),
    }
    tokens = {
        "admin": auth_headers("admin"),
        "designer": auth_headers("alice"),
        "maker": auth_headers("bob"),
    }
    return users, tokens


def _register_admin(client, admin_headers, username):
    response = client.post(
        "/api/v1/auth/register",
        headers=admin_headers,
        json={
            "username": username,
            "password": PASSWORD,
            "role": "admin",
            "display_name": username,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_list_users_pagination_and_filters(client, register, auth_headers):
    users, tokens = _seed(register, auth_headers)
    headers = tokens["admin"]

    # 准备筛选数据：改显示名、禁用一名版师
    assert (
        client.patch(
            f"/api/v1/users/{users['designer']['id']}",
            headers=headers,
            json={"display_name": "Alice Zhang"},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/users/{users['maker']['id']}",
            headers=headers,
            json={"is_active": False},
        ).status_code
        == 200
    )

    response = client.get("/api/v1/users", headers=headers)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["total"] == 3
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert len(data["items"]) == 3
    assert "password_hash" not in response.text

    page1 = client.get(
        "/api/v1/users", headers=headers, params={"page": 1, "page_size": 2}
    ).json()
    page2 = client.get(
        "/api/v1/users", headers=headers, params={"page": 2, "page_size": 2}
    ).json()
    assert page1["total"] == 3
    assert len(page1["items"]) == 2
    assert len(page2["items"]) == 1
    assert page2["page"] == 2

    # keyword 匹配显示名，也匹配用户名
    by_display = client.get(
        "/api/v1/users", headers=headers, params={"keyword": "Zhang"}
    ).json()
    assert [item["username"] for item in by_display["items"]] == ["alice"]
    by_username = client.get(
        "/api/v1/users", headers=headers, params={"keyword": "bo"}
    ).json()
    assert [item["username"] for item in by_username["items"]] == ["bob"]

    by_role = client.get(
        "/api/v1/users", headers=headers, params={"role": "pattern_maker"}
    ).json()
    assert by_role["total"] == 1
    assert by_role["items"][0]["username"] == "bob"

    active = client.get(
        "/api/v1/users", headers=headers, params={"is_active": True}
    ).json()
    inactive = client.get(
        "/api/v1/users", headers=headers, params={"is_active": False}
    ).json()
    assert active["total"] == 2
    assert inactive["total"] == 1
    assert inactive["items"][0]["username"] == "bob"


def test_user_detail_and_404(client, register, auth_headers):
    users, tokens = _seed(register, auth_headers)
    headers = tokens["admin"]

    response = client.get(f"/api/v1/users/{users['designer']['id']}", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "alice"
    assert data["role"] == "designer"
    assert "password_hash" not in response.text

    assert client.get("/api/v1/users/999999", headers=headers).status_code == 404
    assert (
        client.patch(
            "/api/v1/users/999999", headers=headers, json={"display_name": "x"}
        ).status_code
        == 404
    )


def test_update_user_role_active_and_display_name(
    client, register, auth_headers
):
    users, tokens = _seed(register, auth_headers)
    headers = tokens["admin"]
    user_id = users["designer"]["id"]

    response = client.patch(
        f"/api/v1/users/{user_id}",
        headers=headers,
        json={"role": "pattern_maker", "display_name": "Alice Zhang"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["role"] == "pattern_maker"
    assert data["role_label"] == "工厂版师"
    assert data["display_name"] == "Alice Zhang"
    assert "password_hash" not in response.text

    # 禁用后不能登录；重新启用后恢复，角色变更生效
    response = client.patch(
        f"/api/v1/users/{user_id}", headers=headers, json={"is_active": False}
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": PASSWORD},
    )
    assert login.status_code == 403

    response = client.patch(
        f"/api/v1/users/{user_id}", headers=headers, json={"is_active": True}
    )
    assert response.status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": PASSWORD},
    )
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "pattern_maker"


def test_update_user_validation(client, register, auth_headers):
    users, tokens = _seed(register, auth_headers)
    headers = tokens["admin"]
    user_id = users["designer"]["id"]

    assert (
        client.patch(
            f"/api/v1/users/{user_id}", headers=headers, json={"role": "superuser"}
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/api/v1/users/{user_id}",
            headers=headers,
            json={"display_name": "x" * 61},
        ).status_code
        == 422
    )


def test_user_management_requires_admin(client, register, auth_headers):
    users, tokens = _seed(register, auth_headers)
    user_id = users["designer"]["id"]

    assert client.get("/api/v1/users").status_code == 401
    assert client.get(f"/api/v1/users/{user_id}").status_code == 401
    assert (
        client.patch(
            f"/api/v1/users/{user_id}", json={"display_name": "x"}
        ).status_code
        == 401
    )

    for role in ("designer", "maker"):
        headers = tokens[role]
        assert client.get("/api/v1/users", headers=headers).status_code == 403
        assert (
            client.get(f"/api/v1/users/{user_id}", headers=headers).status_code == 403
        )
        assert (
            client.patch(
                f"/api/v1/users/{user_id}",
                headers=headers,
                json={"display_name": "x"},
            ).status_code
            == 403
        )


def test_admin_cannot_disable_or_demote_self(client, register, auth_headers):
    users, tokens = _seed(register, auth_headers)
    headers = tokens["admin"]
    # 增加第二个管理员，避免触发「最后一个管理员」保护
    _register_admin(client, headers, "admin2")

    data = client.patch(
        f"/api/v1/users/{users['admin']['id']}",
        headers=headers,
        json={"is_active": False},
    )
    assert data.status_code == 400
    assert data.json()["detail"] == "管理员不能禁用自己的账号"

    data = client.patch(
        f"/api/v1/users/{users['admin']['id']}",
        headers=headers,
        json={"role": "designer"},
    )
    assert data.status_code == 400
    assert data.json()["detail"] == "管理员不能将自己的角色降级为非管理员"

    me = client.get(
        f"/api/v1/users/{users['admin']['id']}", headers=headers
    ).json()
    assert me["role"] == "admin"
    assert me["is_active"] is True


def test_last_active_admin_cannot_be_disabled_or_demoted(
    client, register, auth_headers
):
    users, tokens = _seed(register, auth_headers)
    headers = tokens["admin"]
    admin_id = users["admin"]["id"]

    disabled = client.patch(
        f"/api/v1/users/{admin_id}", headers=headers, json={"is_active": False}
    )
    assert disabled.status_code == 400
    assert disabled.json()["detail"] == "不能禁用或降级最后一个启用中的管理员"

    demoted = client.patch(
        f"/api/v1/users/{admin_id}", headers=headers, json={"role": "designer"}
    )
    assert demoted.status_code == 400
    assert demoted.json()["detail"] == "不能禁用或降级最后一个启用中的管理员"

    me = client.get(f"/api/v1/users/{admin_id}", headers=headers).json()
    assert me["role"] == "admin"
    assert me["is_active"] is True
