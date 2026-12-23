"""车间工单接口：创建工单、更新状态、查询工单、操作记录、导出 PDF。"""
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import BomRecord, Project, User, WorkOrder, WorkOrderEvent
from ..schemas import (
    WorkOrderCreate,
    WorkOrderEventListOut,
    WorkOrderEventOut,
    WorkOrderListOut,
    WorkOrderOut,
    WorkOrderStatusUpdate,
    WorkOrderUpdate,
)
from ..security import get_current_user
from ..services import work_order_pdf, work_order_process_pdf

router = APIRouter(prefix="/work-orders", tags=["车间工单"])

_STATUS_PATTERN = "^(pending|in_progress|completed|cancelled)$"
_STATUS_LABELS = {
    "pending": "待生产",
    "in_progress": "生产中",
    "completed": "已完成",
    "cancelled": "已取消",
}
# 服务端状态机：允许的迁移（单一事实来源，与前端按钮约束保持一致）
ALLOWED_STATUS_TRANSITIONS = {
    "pending": {"in_progress", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": {"pending"},
}
# 编辑接口可修改的字段及其中文说明（仅用于 updated 事件的 detail）
_EDITABLE_FIELDS = (
    ("title", "款式 / 工单标题"),
    ("quantity", "生产数量"),
    ("workshop", "生产车间"),
    ("priority", "优先级"),
    ("assignee", "负责人"),
    ("remark", "生产说明"),
    ("project_id", "关联项目"),
    ("bom_id", "关联 BOM"),
    ("due_date", "交货日期"),
)
# 这几个字段允许显式传 null 解除原值；其余基础字段传 null 时保持原行为（忽略）
_NULLABLE_UPDATE_FIELDS = {"project_id", "bom_id", "due_date"}


def _to_out(order: WorkOrder) -> WorkOrderOut:
    """ORM 工单对象转响应模型。"""
    return WorkOrderOut(
        id=order.id,
        order_no=order.order_no,
        title=order.title,
        project_id=order.project_id,
        bom_id=order.bom_id,
        quantity=order.quantity or 0,
        workshop=order.workshop or "",
        priority=order.priority or "normal",
        assignee=order.assignee or "",
        remark=order.remark or "",
        due_date=order.due_date,
        status=order.status or "pending",
        status_updated_at=order.status_updated_at or order.created_at,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


def _get_or_404(work_order_id: int, db: Session) -> WorkOrder:
    order = db.query(WorkOrder).filter(WorkOrder.id == work_order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="工单不存在")
    return order


def _status_label(value: Optional[str]) -> str:
    return _STATUS_LABELS.get(value or "", value or "—")


def _ensure_transition_allowed(current_status: str, target_status: str) -> None:
    """校验状态迁移是否合法；非法迁移抛出 409。

    目标状态等于当前状态时按幂等更新放行，其余仅允许
    ALLOWED_STATUS_TRANSITIONS 中声明的迁移。
    """
    if target_status == current_status:
        return
    if target_status in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
        return
    raise HTTPException(
        status_code=409,
        detail=(
            f"工单状态不能从「{_status_label(current_status)}」"
            f"变更为「{_status_label(target_status)}」"
        ),
    )


def _operator_name(user: User) -> str:
    """操作人姓名快照：优先显示名称，未填写时回退登录名。"""
    return (user.display_name or "").strip() or user.username


def _add_event(
    db: Session,
    *,
    work_order_id: int,
    action: str,
    operator: User,
    from_status: Optional[str] = None,
    to_status: Optional[str] = None,
    detail: str = "",
    created_at: Optional[datetime] = None,
) -> WorkOrderEvent:
    """在当前事务中追加一条审计事件，由调用方统一 commit。"""
    event = WorkOrderEvent(
        work_order_id=work_order_id,
        action=action,
        from_status=from_status,
        to_status=to_status,
        operator_id=operator.id,
        operator_name=_operator_name(operator),
        detail=detail,
        created_at=created_at or datetime.now(),
    )
    db.add(event)
    return event


@router.post("", response_model=WorkOrderOut, status_code=201, summary="创建工单")
def create_work_order(
    payload: WorkOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建车间生产工单，自动生成工单号。"""
    # 校验关联记录，避免产生悬空引用
    if payload.project_id is not None:
        exists = db.query(Project).filter(Project.id == payload.project_id).first()
        if not exists:
            raise HTTPException(status_code=404, detail="关联项目不存在")
    if payload.bom_id is not None:
        exists = db.query(BomRecord).filter(BomRecord.id == payload.bom_id).first()
        if not exists:
            raise HTTPException(status_code=404, detail="关联 BOM 记录不存在")

    now = datetime.now()
    # 工单号：WO + 日期 + 随机串，避免并发下重复
    order_no = f"WO{now:%Y%m%d}{uuid.uuid4().hex[:6].upper()}"

    order = WorkOrder(
        order_no=order_no,
        title=payload.title,
        project_id=payload.project_id,
        bom_id=payload.bom_id,
        quantity=payload.quantity,
        workshop=payload.workshop,
        priority=payload.priority,
        assignee=payload.assignee,
        remark=payload.remark,
        due_date=payload.due_date,
        status=payload.status,
        status_updated_at=now,
    )
    db.add(order)
    db.flush()  # 先取得新工单主键，供事件表外键引用
    _add_event(
        db,
        work_order_id=order.id,
        action="created",
        operator=current_user,
        to_status=order.status or "pending",
        detail="创建工单",
        created_at=now,
    )
    db.commit()
    db.refresh(order)
    return _to_out(order)


@router.get("", response_model=WorkOrderListOut, summary="查询工单列表")
def list_work_orders(
    status: Optional[str] = Query(None, pattern=_STATUS_PATTERN, description="按状态筛选"),
    workshop: Optional[str] = Query(None, description="按车间筛选"),
    project_id: Optional[int] = Query(None, description="按项目筛选"),
    keyword: Optional[str] = Query(None, description="关键词：工单号/款式/负责人"),
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
):
    query = db.query(WorkOrder)

    if status:
        query = query.filter(WorkOrder.status == status)
    if workshop and workshop.strip():
        query = query.filter(WorkOrder.workshop == workshop.strip())
    if project_id is not None:
        query = query.filter(WorkOrder.project_id == project_id)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        query = query.filter(or_(
            WorkOrder.order_no.like(like),
            WorkOrder.title.like(like),
            WorkOrder.assignee.like(like),
        ))

    total = query.count()
    orders = (
        query.order_by(WorkOrder.created_at.desc(), WorkOrder.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return WorkOrderListOut(
        total=total,
        page=page,
        page_size=page_size,
        items=[_to_out(order) for order in orders],
    )


@router.get("/{work_order_id}", response_model=WorkOrderOut, summary="查询工单详情")
def get_work_order(work_order_id: int, db: Session = Depends(get_db)):
    return _to_out(_get_or_404(work_order_id, db))


@router.put("/{work_order_id}", response_model=WorkOrderOut, summary="编辑工单")
def update_work_order(
    work_order_id: int,
    payload: WorkOrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """编辑工单基础信息；状态变更请使用状态更新接口。"""
    order = _get_or_404(work_order_id, db)
    data = payload.model_dump(exclude_unset=True)

    if data.get("project_id") is not None:
        exists = db.query(Project).filter(Project.id == data["project_id"]).first()
        if not exists:
            raise HTTPException(status_code=404, detail="关联项目不存在")
    if data.get("bom_id") is not None:
        exists = db.query(BomRecord).filter(BomRecord.id == data["bom_id"]).first()
        if not exists:
            raise HTTPException(status_code=404, detail="关联 BOM 记录不存在")

    # 只有值真正发生变化的字段才写入并计入审计说明；
    # project_id / bom_id / due_date 允许传 null 以解除关联。
    changed_fields = []
    for field, label in _EDITABLE_FIELDS:
        if field not in data:
            continue
        new_value = data[field]
        if field not in _NULLABLE_UPDATE_FIELDS and new_value is None:
            continue
        old_value = getattr(order, field)
        if old_value != new_value:
            setattr(order, field, new_value)
            changed_fields.append((field, label))

    if changed_fields:
        detail = "修改字段：" + "、".join(
            f"{field}（{label}）" for field, label in changed_fields
        )
        _add_event(
            db,
            work_order_id=order.id,
            action="updated",
            operator=current_user,
            detail=detail,
        )

    db.commit()
    db.refresh(order)
    return _to_out(order)


@router.patch(
    "/{work_order_id}/status",
    response_model=WorkOrderOut,
    summary="更新工单状态",
    responses={409: {"description": "当前状态不允许迁移到目标状态"}},
)
def update_work_order_status(
    work_order_id: int,
    payload: WorkOrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新工单状态、记录状态变更时间并写入审计事件。

    仅允许 pending → in_progress / cancelled、in_progress → completed / cancelled、
    cancelled → pending；非法迁移返回 409，且不修改状态、时间戳与审计事件。
    状态与当前值一致时不写入事件，仍按原有行为返回 200 并刷新状态更新时间。
    """
    order = _get_or_404(work_order_id, db)
    previous_status = order.status or "pending"
    # 非法迁移必须在任何写入之前拦截，避免状态 / 时间戳 / 审计事件被部分修改
    _ensure_transition_allowed(previous_status, payload.status)
    now = datetime.now()
    order.status = payload.status
    order.status_updated_at = now
    if payload.status != previous_status:
        _add_event(
            db,
            work_order_id=order.id,
            action="status_changed",
            operator=current_user,
            from_status=previous_status,
            to_status=payload.status,
            detail=(
                f"状态由「{_status_label(previous_status)}」"
                f"变更为「{_status_label(payload.status)}」"
            ),
            created_at=now,
        )
    db.commit()
    db.refresh(order)
    return _to_out(order)


@router.get(
    "/{work_order_id}/events",
    response_model=WorkOrderEventListOut,
    summary="查询工单操作记录",
)
def list_work_order_events(work_order_id: int, db: Session = Depends(get_db)):
    """按时间倒序返回工单的创建、编辑与状态流转记录（最新在前）。"""
    _get_or_404(work_order_id, db)
    events = (
        db.query(WorkOrderEvent)
        .filter(WorkOrderEvent.work_order_id == work_order_id)
        .order_by(WorkOrderEvent.created_at.desc(), WorkOrderEvent.id.desc())
        .all()
    )
    return WorkOrderEventListOut(
        total=len(events),
        items=[WorkOrderEventOut.model_validate(event) for event in events],
    )


@router.get("/{work_order_id}/pdf", summary="导出工单 PDF")
def export_work_order_pdf(work_order_id: int, db: Session = Depends(get_db)):
    """生成工单 PDF；若工单关联 BOM，则附带物料清单。"""
    order = _get_or_404(work_order_id, db)

    bom_record = None
    if order.bom_id is not None:
        bom_record = db.query(BomRecord).filter(BomRecord.id == order.bom_id).first()

    pdf_bytes = work_order_pdf.build_work_order_pdf(order, bom_record)

    # 中文文件名使用 RFC 5987 编码，同时提供 ASCII 兜底文件名
    filename = f"工单_{order.order_no}.pdf"
    disposition = (
        f"attachment; filename=work_order_{order.id}.pdf; "
        f"filename*=UTF-8''{quote(filename)}"
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": disposition},
    )


@router.get("/{work_order_id}/process-pdf", summary="导出工艺 PDF")
def export_work_order_process_pdf(work_order_id: int, db: Session = Depends(get_db)):
    """生成工艺 PDF：工单基本信息 + 项目工艺解析 + 关联 BOM 物料清单。

    未关联项目 / BOM 或工艺解析 JSON 非法时按空数据生成，仍返回可下载的 PDF。
    """
    order = _get_or_404(work_order_id, db)

    project = None
    if order.project_id is not None:
        project = db.query(Project).filter(Project.id == order.project_id).first()

    bom_record = None
    if order.bom_id is not None:
        bom_record = db.query(BomRecord).filter(BomRecord.id == order.bom_id).first()

    pdf_bytes = work_order_process_pdf.build_work_order_process_pdf(
        order, project, bom_record
    )

    # 中文文件名使用 RFC 5987 编码，同时提供 ASCII 兜底文件名
    filename = f"工艺单_{order.order_no}.pdf"
    disposition = (
        f"attachment; filename=process_sheet_{order.id}.pdf; "
        f"filename*=UTF-8''{quote(filename)}"
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": disposition},
    )
