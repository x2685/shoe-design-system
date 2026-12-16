"""Pytest 公共夹具：临时数据库、mock 模型、TestClient。"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

_TEST_TMP = Path(tempfile.mkdtemp(prefix="shoe-design-tests-"))
os.environ["SHOE_DATABASE_URL"] = f"sqlite:///{(_TEST_TMP / 'test.db').as_posix()}"
os.environ["SHOE_SECRET_KEY"] = "test-secret-key"
os.environ["IMAGE_PROVIDER"] = "mock"
os.environ["LLM_PROMPT_ENABLED"] = "0"
os.environ["SILICONFLOW_API_KEY"] = ""
os.environ["ARK_API_KEY"] = ""
os.environ["DEEPSEEK_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    """每个用例使用干净的临时数据库。"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def register(client):
    """注册账号并断言成功；首个账号会自动成为管理员。"""

    def _register(username: str, role: str, password: str = "pass1234"):
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": username,
                "password": password,
                "role": role,
                "display_name": username,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _register


@pytest.fixture()
def auth_headers(client):
    """登录并返回 Bearer 请求头。"""

    def _login(username: str, password: str = "pass1234"):
        response = client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )
        assert response.status_code == 200, response.text
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _login


@pytest.fixture()
def isolated_static(tmp_path, monkeypatch):
    """把生成/上传图片目录重定向到 pytest 临时目录。"""
    static_root = tmp_path / "static"
    generated = static_root / "generated"
    uploads = static_root / "uploads"
    analyzed = static_root / "analyzed"
    generated.mkdir(parents=True)
    uploads.mkdir(parents=True)
    analyzed.mkdir(parents=True)

    from app.routers import analyze as analyze_router
    from app.routers import generate as generate_router
    from app.services import storage

    monkeypatch.setattr(generate_router, "GENERATED_DIR", generated)
    monkeypatch.setattr(generate_router, "UPLOAD_DIR", uploads)
    monkeypatch.setattr(analyze_router, "ANALYZED_DIR", analyzed)
    monkeypatch.setattr(analyze_router, "UPLOAD_DIR", uploads)
    monkeypatch.setattr(storage, "STATIC_DIR", static_root)
    return static_root


def pytest_sessionfinish(session, exitstatus):
    try:
        engine.dispose()
    finally:
        shutil.rmtree(_TEST_TMP, ignore_errors=True)
