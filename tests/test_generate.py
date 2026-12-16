"""鞋面生成接口与自定义负向提示词测试。"""
from io import BytesIO

from PIL import Image


def _admin_headers(register, auth_headers):
    register("admin", "admin")
    return auth_headers("admin")


def _png_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (64, 64), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def test_text_generate_uses_template_negative_prompt(
    client, register, auth_headers, isolated_static
):
    headers = _admin_headers(register, auth_headers)
    response = client.post(
        "/api/v1/generate/text",
        headers=headers,
        json={
            "prompt": "轻量网布跑鞋鞋面，侧面冲孔",
            "width": 256,
            "height": 256,
            "count": 1,
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["negative_prompt"].strip()
    assert len(data["images"]) == 1


def test_text_generate_custom_negative_prompt(
    client, register, auth_headers, isolated_static
):
    headers = _admin_headers(register, auth_headers)
    custom = "水印，文字，品牌 logo，阴影"
    response = client.post(
        "/api/v1/generate/text",
        headers=headers,
        json={
            "prompt": "轻量网布跑鞋鞋面，侧面冲孔",
            "width": 256,
            "height": 256,
            "count": 2,
            "negative_prompt": custom,
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["negative_prompt"] == custom
    assert len(data["images"]) == 2
    assert data["provider"] == "mock"


def test_image_generate_custom_negative_prompt(
    client, register, auth_headers, isolated_static
):
    headers = _admin_headers(register, auth_headers)
    custom = "水印，文字，阴影，低分辨率"
    response = client.post(
        "/api/v1/generate/image",
        headers=headers,
        files={"file": ("ref.png", _png_bytes(), "image/png")},
        data={
            "instruction": "改成高帮并增加侧面冲孔",
            "negative_prompt": custom,
            "count": "1",
            "output_mode": "lineart",
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["negative_prompt"] == custom
    assert len(data["images"]) == 1
    assert data["provider"] == "mock"
    assert data["fallback"] is True
    assert data["input_image_url"].startswith("/static/")
    assert list((isolated_static / "generated").glob("*.png"))
    assert list((isolated_static / "uploads").glob("*.png"))


def test_image_generate_uses_template_negative_prompt(
    client, register, auth_headers, isolated_static
):
    headers = _admin_headers(register, auth_headers)
    response = client.post(
        "/api/v1/generate/image",
        headers=headers,
        files={"file": ("ref.png", _png_bytes(), "image/png")},
        data={
            "instruction": "改成高帮并增加侧面冲孔",
            "count": "1",
            "output_mode": "lineart",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["negative_prompt"].strip()


def test_image_model_forwards_final_negative_prompt(monkeypatch):
    """服务层应把最终生效的负向提示词传给 provider。"""
    from app.services import image_model, image_provider

    captured = {}

    class FakeProvider:
        name = "fake"

        def text_to_image(self, prompt, negative_prompt="", size=None, seed=None, count=1):
            captured["negative_prompt"] = negative_prompt
            return image_provider.GenerationResult(
                images=[Image.new("RGB", (32, 32), "white")],
                provider="fake",
                model="fake-model",
                seed=1,
            )

    monkeypatch.setattr(image_provider, "get_provider", lambda: FakeProvider())
    outcome = image_model.generate_upper_from_text(
        "跑鞋线稿",
        width=256,
        height=256,
        negative_prompt="不要水印",
    )
    assert outcome.negative_prompt == "不要水印"
    assert captured["negative_prompt"] == "不要水印"
