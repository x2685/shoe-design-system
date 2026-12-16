"""车间工单接口：创建工单、更新状态、查询工单、导出 PDF。"""
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import BomRecord, Project, WorkOrder
from ..schemas import (
    WorkOrderCreate,
    WorkOrderListOut,
    WorkOrderOut,
    WorkOrderStatusUpdate,
    WorkOrderUpdate,
)
from ..services import work_order_pdf

router = APIRouter(prefix="/work-orders", tags=["车间工单"])

_STATUS_PATTERN = "^(pending|in_progress|completed|cancelled)$"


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


@router.post("", response_model=WorkOrderOut, status_code=201, summary="创建工单")
def create_work_order(payload: WorkOrderCreate, db: Session = Depends(get_db)):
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

    for field in ("title", "quantity", "workshop", "priority", "assignee", "remark"):
        if field in data and data[field] is not None:
            setattr(order, field, data[field])

    # project_id / bom_id / due_date 允许传 null 以解除关联
    if "project_id" in data:
        order.project_id = data["project_id"]
    if "bom_id" in data:
        order.bom_id = data["bom_id"]
    if "due_date" in data:
        order.due_date = data["due_date"]

    db.commit()
    db.refresh(order)
    return _to_out(order)


@router.patch(
    "/{work_order_id}/status",
    response_model=WorkOrderOut,
    summary="更新工单状态",
)
def update_work_order_status(
    work_order_id: int,
    payload: WorkOrderStatusUpdate,
    db: Session = Depends(get_db),
):
    """更新工单状态并记录状态变更时间。"""
    order = _get_or_404(work_order_id, db)
    order.status = payload.status
    order.status_updated_at = datetime.now()
    db.commit()
    db.refresh(order)
    return _to_out(order)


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
