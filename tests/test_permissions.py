"""三角色权限矩阵测试。"""
from io import BytesIO

from PIL import Image, ImageDraw


def _png_bytes() -> bytes:
    """画一张带轮廓的测试图，供工艺解析接口使用。"""
    image = Image.new("RGB", (200, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle([20, 20, 180, 180], outline="black", width=4)
    draw.line([30, 100, 170, 100], fill="black", width=2)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _tokens(register, auth_headers):
    register("admin", "admin")
    register("designer", "designer")
    register("maker", "pattern_maker")
    return {
        "admin": auth_headers("admin"),
        "designer": auth_headers("designer"),
        "maker": auth_headers("maker"),
    }


def _generate_text(client, headers):
    return client.post(
        "/api/v1/generate/text",
        headers=headers,
        json={
            "prompt": "轻量网布跑鞋鞋面",
            "width": 256,
            "height": 256,
            "count": 1,
        },
    )


def _analyze(client, headers):
    return client.post(
        "/api/v1/analyze",
        headers=headers,
        files={"file": ("shoe.png", _png_bytes(), "image/png")},
    )


def test_designer_permissions(client, register, auth_headers, isolated_static):
    tokens = _tokens(register, auth_headers)
    headers = tokens["designer"]

    assert client.get("/api/v1/projects", headers=headers).status_code == 200
    assert client.get("/api/v1/materials", headers=headers).status_code == 200
    assert _analyze(client, headers).status_code == 200
    assert _generate_text(client, headers).status_code == 200
    assert client.get("/api/v1/bom", headers=headers).status_code == 403
    assert client.get("/api/v1/work-orders", headers=headers).status_code == 403


def test_pattern_maker_permissions(client, register, auth_headers, isolated_static):
    tokens = _tokens(register, auth_headers)
    headers = tokens["maker"]

    assert client.get("/api/v1/materials", headers=headers).status_code == 200
    assert _analyze(client, headers).status_code == 200
    assert client.get("/api/v1/bom", headers=headers).status_code == 200
    assert client.get("/api/v1/work-orders", headers=headers).status_code == 200
    assert client.get("/api/v1/projects", headers=headers).status_code == 403
    assert _generate_text(client, headers).status_code == 403


def test_admin_permissions(client, register, auth_headers, isolated_static):
    tokens = _tokens(register, auth_headers)
    headers = tokens["admin"]

    assert client.get("/api/v1/projects", headers=headers).status_code == 200
    assert client.get("/api/v1/materials", headers=headers).status_code == 200
    assert _analyze(client, headers).status_code == 200
    assert client.get("/api/v1/bom", headers=headers).status_code == 200
    assert client.get("/api/v1/work-orders", headers=headers).status_code == 200
    assert _generate_text(client, headers).status_code == 200
