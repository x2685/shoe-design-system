"""管理员用户管理接口：用户列表、详情、角色与启用状态维护。"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import UserListOut, UserOut, UserUpdateRequest
from ..security import ROLE_LABELS, get_current_user

router = APIRouter(prefix="/users", tags=["用户管理"])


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


def _get_or_404(user_id: int, db: Session) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


@router.get("", response_model=UserListOut, summary="查询用户列表")
def list_users(
    keyword: Optional[str] = Query(
        None, max_length=64, description="关键词：用户名 / 显示名"
    ),
    role: Optional[str] = Query(
        None,
        pattern="^(designer|pattern_maker|admin)$",
        description="按角色筛选",
    ),
    is_active: Optional[bool] = Query(None, description="按启用状态筛选"),
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
):
    """管理员分页查询用户，可按关键词、角色、启用状态筛选。"""
    query = db.query(User)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        query = query.filter(
            or_(
                User.username.like(like),
                User.display_name.like(like),
            )
        )
    if role:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    total = query.count()
    users = (
        query.order_by(User.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return UserListOut(
        total=total,
        page=page,
        page_size=page_size,
        items=[_user_out(user) for user in users],
    )


@router.get("/{user_id}", response_model=UserOut, summary="查询用户详情")
def get_user(user_id: int, db: Session = Depends(get_db)):
    return _user_out(_get_or_404(user_id, db))


@router.patch("/{user_id}", response_model=UserOut, summary="修改用户信息")
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """管理员修改用户角色、启用状态或显示名。

    不允许禁用自己或把自己降级为非管理员，也不允许禁用 / 降级最后一个
    启用中的管理员，避免系统失去可用的管理员账号。
    """
    user = _get_or_404(user_id, db)
    data = payload.model_dump(exclude_unset=True)
    # 显式传 null 视为不修改对应字段
    for field in ("role", "is_active", "display_name"):
        if field in data and data[field] is None:
            data.pop(field)

    new_role = data.get("role", user.role)
    new_is_active = data.get("is_active", user.is_active)

    removing_active_admin = (
        user.role == "admin"
        and bool(user.is_active)
        and (new_role != "admin" or not bool(new_is_active))
    )
    if removing_active_admin:
        active_admins = (
            db.query(User)
            .filter(User.role == "admin", User.is_active.is_(True))
            .count()
        )
        if active_admins <= 1:
            raise HTTPException(
                status_code=400,
                detail="不能禁用或降级最后一个启用中的管理员",
            )

    if user.id == current_user.id:
        if data.get("is_active") is False:
            raise HTTPException(status_code=400, detail="管理员不能禁用自己的账号")
        if data.get("role") is not None and data["role"] != "admin":
            raise HTTPException(
                status_code=400,
                detail="管理员不能将自己的角色降级为非管理员",
            )

    if "display_name" in data:
        user.display_name = data["display_name"].strip()
    if "role" in data:
        user.role = data["role"]
    if "is_active" in data:
        user.is_active = data["is_active"]

    db.commit()
    db.refresh(user)
    return _user_out(user)
