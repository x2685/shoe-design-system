"""认证与权限控制。

实现要点：
    - 密码使用 PBKDF2-HMAC-SHA256 + 随机盐存储，校验使用常量时间比较；
    - 访问令牌为 HMAC-SHA256 签名的 JWT 结构（仅用标准库，无额外依赖）；
    - 通过 FastAPI 依赖实现“获取当前用户”与“角色白名单校验”。

角色：
    designer      设计师
    pattern_maker 工厂版师
    admin         管理员
"""
import base64
import hashlib
import hmac
import json
import time
import uuid
from typing import Dict, List, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import SECRET_KEY, TOKEN_EXPIRE_MINUTES
from .database import get_db
from .models import User

# 角色中文名
ROLE_LABELS = {
    "designer": "设计师",
    "pattern_maker": "工厂版师",
    "admin": "管理员",
}

# 模块中文名
MODULE_LABELS = {
    "generate": "鞋面生成",
    "analyze": "工艺解析",
    "projects": "项目管理",
    "materials": "素材库",
    "bom": "BOM核算",
    "work_orders": "车间工单",
}

# 角色 -> 可访问模块（与 main.py 的路由级依赖保持一致）
ROLE_PERMISSIONS: Dict[str, List[str]] = {
    "designer": ["generate", "analyze", "projects", "materials"],
    "pattern_maker": ["analyze", "materials", "bom", "work_orders"],
    "admin": ["generate", "analyze", "projects", "materials", "bom", "work_orders"],
}

_PBKDF2_ITERATIONS = 120_000
_bearer_scheme = HTTPBearer(auto_error=False)


# ---------------- 密码哈希 ----------------
def hash_password(password: str) -> str:
    """生成 PBKDF2 密码哈希，格式：pbkdf2_sha256$迭代次数$盐$哈希。"""
    salt = uuid.uuid4().bytes
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    """校验明文密码与存储哈希是否匹配（常量时间比较）。"""
    try:
        algorithm, iterations, salt_hex, digest_hex = encoded.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


# ---------------- 令牌签发 / 校验 ----------------
def _b64url_encode(raw: bytes) -> str:
    """Base64URL 编码（去掉末尾 =）。"""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    """Base64URL 解码（自动补齐 padding）。"""
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_access_token(user_id: int) -> str:
    """签发访问令牌（HS256）。"""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + TOKEN_EXPIRE_MINUTES * 60,
        "jti": uuid.uuid4().hex,
    }
    segments = [
        _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8")),
        _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")),
    ]
    signing_input = ".".join(segments).encode("ascii")
    signature = hmac.new(SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    segments.append(_b64url_encode(signature))
    return ".".join(segments)


def decode_access_token(token: str) -> Optional[dict]:
    """校验签名与有效期，返回载荷；失败返回 None。"""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None

        signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
        expected = hmac.new(
            SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256
        ).digest()
        if not hmac.compare_digest(expected, _b64url_decode(parts[2])):
            return None

        header = json.loads(_b64url_decode(parts[0]))
        if header.get("alg") != "HS256":
            return None

        payload = json.loads(_b64url_decode(parts[1]))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        if not payload.get("sub"):
            return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


# ---------------- FastAPI 依赖 ----------------
def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """校验 Bearer 令牌并返回当前用户；未登录/无效令牌返回 401。"""
    if credentials is None or not credentials.credentials:
        raise _unauthorized("未登录或缺少访问令牌")

    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise _unauthorized("访问令牌无效或已过期")

    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        raise _unauthorized("访问令牌无效")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise _unauthorized("用户不存在")
    if not user.is_active:
        raise _unauthorized("账号已被禁用")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """可选登录态：无令牌或令牌无效时返回 None，用于公开但可识别的接口。"""
    if credentials is None or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        return None
    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        return None
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        return None
    return user


def require_roles(*roles: str):
    """生成角色白名单依赖：当前用户角色不在白名单内时返回 403。"""
    allowed = set(roles)

    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            labels = "、".join(ROLE_LABELS.get(role, role) for role in roles)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"当前角色无权访问该接口，需要角色：{labels}",
            )
        return current_user

    return checker
