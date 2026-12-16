"""用户权限接口：注册、登录、当前用户校验、角色权限查询。"""
import threading
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import TOKEN_EXPIRE_MINUTES
from ..database import get_db
from ..models import User
from ..schemas import (
    PermissionOut,
    TokenOut,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)
from ..security import (
    MODULE_LABELS,
    ROLE_LABELS,
    ROLE_PERMISSIONS,
    create_access_token,
    get_current_user,
    get_optional_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["用户权限"])

# 单进程内串行化注册流程，避免空库时并发创建多个管理员
_register_lock = threading.Lock()


def _user_out(user: User) -> UserOut:
    """ORM 用户对象转响应模型（不包含密码哈希）。"""
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name or user.username,
        role=user.role,
        role_label=ROLE_LABELS.get(user.role, user.role),
        is_active=bool(user.is_active),
        created_at=user.created_at,
    )


@router.post("/register", response_model=UserOut, status_code=201, summary="用户注册")
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """注册账号。

    - 系统首个账号自动成为管理员（便于初始化）；
    - 之后注册管理员账号必须携带管理员令牌，避免越权提权；
    - 普通账号可选设计师 / 工厂版师。
    """
    username = payload.username.strip().lower()

    with _register_lock:
        if db.query(User).filter(User.username == username).first():
            raise HTTPException(status_code=409, detail="用户名已存在")

        role = payload.role
        total_users = db.query(User).count()
        if total_users == 0:
            # 首个账号强制为管理员，避免系统无管理员可用
            role = "admin"
        elif role == "admin":
            if current_user is None or current_user.role != "admin":
                raise HTTPException(status_code=403, detail="仅管理员可以创建管理员账号")

        user = User(
            username=username,
            password_hash=hash_password(payload.password),
            role=role,
            display_name=payload.display_name.strip() or username,
        )
        db.add(user)
        try:
            db.commit()
        except IntegrityError as exc:  # 并发注册时兜底唯一约束冲突
            db.rollback()
            raise HTTPException(status_code=409, detail="用户名已存在") from exc

    db.refresh(user)
    return _user_out(user)


@router.post("/login", response_model=TokenOut, summary="用户登录")
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    """用户名密码登录，成功返回 Bearer 访问令牌。"""
    username = payload.username.strip().lower()
    user = db.query(User).filter(User.username == username).first()

    # 统一错误提示，避免暴露用户是否存在
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    token = create_access_token(user.id)
    return TokenOut(
        access_token=token,
        token_type="bearer",
        expires_in=TOKEN_EXPIRE_MINUTES * 60,
        user=_user_out(user),
    )


@router.get("/me", response_model=UserOut, summary="获取当前用户（权限校验）")
def get_me(current_user: User = Depends(get_current_user)):
    """校验访问令牌并返回当前登录用户信息。"""
    return _user_out(current_user)


@router.get("/permissions", response_model=PermissionOut, summary="查询当前角色权限")
def get_permissions(current_user: User = Depends(get_current_user)):
    """返回当前角色可访问模块，以及完整角色-模块矩阵。"""
    return PermissionOut(
        user_id=current_user.id,
        username=current_user.username,
        role=current_user.role,
        role_label=ROLE_LABELS.get(current_user.role, current_user.role),
        allowed_modules=ROLE_PERMISSIONS.get(current_user.role, []),
        module_labels=MODULE_LABELS,
        role_matrix=ROLE_PERMISSIONS,
    )
