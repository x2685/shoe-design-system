"""BOM 物料核算接口：裁片面积、损耗、面料用量与辅料预估。"""
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AnalysisRecord, BomItem, BomRecord
from ..schemas import (
    BomCalculateRequest,
    BomItemOut,
    BomListItem,
    BomListOut,
    BomPieceOut,
    BomResponse,
)
from ..services import bom_calc

router = APIRouter(prefix="/bom", tags=["BOM核算"])


def _to_response(record: BomRecord) -> BomResponse:
    """ORM 核算记录转响应模型。"""
    try:
        pieces = [BomPieceOut(**item) for item in json.loads(record.pieces_json or "[]")]
    except (json.JSONDecodeError, TypeError):
        pieces = []

    items = [
        BomItemOut(
            id=item.id,
            category=item.category or "",
            name=item.name or "",
            spec=item.spec or "",
            quantity=item.quantity or 0.0,
            unit=item.unit or "",
            unit_price=item.unit_price or 0.0,
            amount=item.amount or 0.0,
            remark=item.remark or "",
        )
        for item in sorted(record.items, key=lambda row: row.id)
    ]

    return BomResponse(
        bom_id=record.id,
        project_id=record.project_id,
        analysis_id=record.analysis_id,
        piece_count=record.piece_count or 0,
        loss_rate=record.loss_rate or 0.0,
        net_area_m2=record.net_area_m2 or 0.0,
        gross_area_m2=record.gross_area_m2 or 0.0,
        fabric_length_m=record.fabric_length_m or 0.0,
        total_cost=record.total_cost or 0.0,
        pieces=pieces,
        items=items,
        summary_text=record.summary_text or "",
        created_at=record.created_at,
    )


def _get_or_404(bom_id: int, db: Session) -> BomRecord:
    record = db.query(BomRecord).filter(BomRecord.id == bom_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="BOM 记录不存在")
    return record


@router.post("/calculate", response_model=BomResponse, status_code=201, summary="BOM 物料核算")
def calculate_bom(payload: BomCalculateRequest, db: Session = Depends(get_db)):
    """接收裁片坐标（或复用工艺解析结果），计算面积并生成 BOM 物料清单。"""
    pieces = [piece.model_dump() for piece in payload.pieces]
    coordinate_type = payload.coordinate_type
    image_size = payload.image_size.model_dump() if payload.image_size else None

    # 提供 analysis_id 时校验解析记录，并在未显式传坐标时复用其裁片像素坐标
    if payload.analysis_id is not None:
        analysis = (
            db.query(AnalysisRecord)
            .filter(AnalysisRecord.id == payload.analysis_id)
            .first()
        )
        if not analysis:
            raise HTTPException(status_code=404, detail="工艺解析记录不存在")

        if not pieces:
            try:
                analysis_data = json.loads(analysis.result_json or "{}")
            except json.JSONDecodeError:
                analysis_data = {}

            raw_pieces = analysis_data.get("pieces") or []
            if not raw_pieces:
                raise HTTPException(status_code=400, detail="该工艺解析记录中没有可用裁片")

            pieces = [
                {
                    "name": item.get("name", "裁片"),
                    "material": "面料",
                    "polygon": item.get("pixel_polygon") or [],
                }
                for item in raw_pieces
            ]
            coordinate_type = "pixel"
            if image_size is None:
                image_size = analysis_data.get("image_size")

    if not pieces:
        raise HTTPException(
            status_code=400,
            detail="请提供裁片坐标 pieces，或提供 analysis_id 复用工艺解析结果",
        )

    try:
        result = bom_calc.calculate_bom(
            pieces,
            coordinate_type=coordinate_type,
            image_size=image_size,
            mm_per_pixel=payload.mm_per_pixel,
            loss_rate=payload.loss_rate,
            fabric_width_mm=payload.fabric_width_mm,
            fabric_utilization=payload.fabric_utilization,
            include_accessories=payload.include_accessories,
            stitch_length_mm=payload.stitch_length_mm,
            hole_count=payload.hole_count,
            prices={
                "fabric_price_per_m": payload.fabric_price_per_m,
                "thread_price_per_m": payload.thread_price_per_m,
                "hole_price_per_piece": payload.hole_price_per_piece,
                "glue_price_per_kg": payload.glue_price_per_kg,
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # 保存核算记录与物料明细行
    record = BomRecord(
        project_id=payload.project_id,
        analysis_id=payload.analysis_id,
        piece_count=result["piece_count"],
        loss_rate=payload.loss_rate,
        mm_per_pixel=payload.mm_per_pixel,
        fabric_width_mm=payload.fabric_width_mm,
        fabric_utilization=payload.fabric_utilization,
        net_area_m2=result["net_area_m2"],
        gross_area_m2=result["gross_area_m2"],
        fabric_length_m=result["fabric_length_m"],
        total_cost=result["total_cost"],
        pieces_json=json.dumps(result["pieces"], ensure_ascii=False),
        summary_text=result["summary_text"],
    )
    for item in result["items"]:
        record.items.append(BomItem(**item))

    db.add(record)
    db.commit()
    db.refresh(record)
    return _to_response(record)


@router.get("", response_model=BomListOut, summary="查询 BOM 核算记录列表")
def list_bom_records(
    project_id: Optional[int] = Query(None, description="按项目筛选"),
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
):
    query = db.query(BomRecord)
    if project_id is not None:
        query = query.filter(BomRecord.project_id == project_id)

    total = query.count()
    records = (
        query.order_by(BomRecord.created_at.desc(), BomRecord.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = [
        BomListItem(
            bom_id=record.id,
            project_id=record.project_id,
            analysis_id=record.analysis_id,
            piece_count=record.piece_count or 0,
            loss_rate=record.loss_rate or 0.0,
            net_area_m2=record.net_area_m2 or 0.0,
            gross_area_m2=record.gross_area_m2 or 0.0,
            fabric_length_m=record.fabric_length_m or 0.0,
            total_cost=record.total_cost or 0.0,
            created_at=record.created_at,
        )
        for record in records
    ]
    return BomListOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/{bom_id}", response_model=BomResponse, summary="查询 BOM 核算详情")
def get_bom_record(bom_id: int, db: Session = Depends(get_db)):
    return _to_response(_get_or_404(bom_id, db))


@router.delete("/{bom_id}", summary="删除 BOM 核算记录")
def delete_bom_record(bom_id: int, db: Session = Depends(get_db)):
    """删除核算记录，物料明细行会级联删除。"""
    record = _get_or_404(bom_id, db)
    db.delete(record)
    db.commit()
    return {"message": "BOM 记录已删除", "bom_id": bom_id}
