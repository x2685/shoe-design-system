"""素材库接口：上传鞋样图片、自动/手动标签、关键词检索。"""
import json
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import MATERIALS_DIR
from ..database import get_db
from ..models import Material
from ..schemas import (
    MaterialListOut,
    MaterialOut,
    MaterialTagUpdate,
    MaterialUpdate,
)
from ..services import material_tags, storage

router = APIRouter(prefix="/materials", tags=["素材库"])


def _load_tags(text: Optional[str]) -> List[str]:
    """解析数据库中的标签字段，兼容 JSON 与旧版逗号分隔格式。"""
    if not text:
        return []
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return [str(tag) for tag in data]
    except json.JSONDecodeError:
        pass
    return [tag.strip() for tag in text.split(",") if tag.strip()]


def _dump_tags(tags: List[str]) -> str:
    """清洗标签并序列化为 JSON 文本。"""
    return json.dumps(material_tags.normalize_tags(tags), ensure_ascii=False)


def _to_out(material: Material) -> MaterialOut:
    """ORM 素材对象转响应模型。"""
    return MaterialOut(
        id=material.id,
        name=material.name,
        description=material.description or "",
        category=material.category or "",
        image_url=material.image_url or "",
        width=material.width or 0,
        height=material.height or 0,
        file_size=material.file_size or 0,
        tags=_load_tags(material.tags),
        created_at=material.created_at,
        updated_at=material.updated_at,
    )


def _get_or_404(material_id: int, db: Session) -> Material:
    material = db.query(Material).filter(Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="素材不存在")
    return material


@router.post("/upload", response_model=MaterialOut, status_code=201, summary="上传鞋样素材")
def upload_material(
    file: UploadFile = File(..., description="鞋样图片"),
    name: Optional[str] = Form(None, description="素材名称，缺省取原文件名"),
    description: str = Form("", description="素材描述"),
    category: str = Form("", description="素材分类"),
    auto_tag: bool = Form(True, description="是否自动生成标签"),
    db: Session = Depends(get_db),
):
    """上传鞋样图片：自动保存到素材目录，并按图像内容生成初始标签。"""
    try:
        image = storage.load_upload_image(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    image_url = storage.save_pil_image(image, MATERIALS_DIR, prefix="material")
    file_path = storage.resolve_static_url(image_url)
    width, height = image.size

    stem = Path(file.filename or "").stem.strip() or "未命名素材"
    tags = material_tags.generate_tags(image) if auto_tag else ["鞋样"]

    material = Material(
        name=(name or stem)[:120],
        description=description,
        category=category[:60],
        image_url=image_url,
        width=width,
        height=height,
        file_size=file_path.stat().st_size,
        tags=_dump_tags(tags),
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return _to_out(material)


@router.get("", response_model=MaterialListOut, summary="检索素材列表")
def list_materials(
    keyword: Optional[str] = Query(None, description="关键词：匹配名称/描述/分类/标签"),
    tag: Optional[str] = Query(None, description="按标签精确筛选"),
    category: Optional[str] = Query(None, description="按分类筛选"),
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
):
    """关键词检索素材：名称、描述、分类、标签任一命中即可。"""
    query = db.query(Material)

    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        query = query.filter(or_(
            Material.name.like(like),
            Material.description.like(like),
            Material.category.like(like),
            Material.tags.like(like),
        ))

    if tag and tag.strip():
        # 标签以 JSON 数组存储，用带引号的片段精确匹配单个标签
        query = query.filter(Material.tags.like(f'%"{tag.strip()}"%'))

    if category and category.strip():
        query = query.filter(Material.category == category.strip())

    total = query.count()
    items = (
        query.order_by(Material.updated_at.desc(), Material.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return MaterialListOut(
        total=total,
        page=page,
        page_size=page_size,
        items=[_to_out(m) for m in items],
    )


@router.get("/tags", response_model=List[str], summary="获取素材标签汇总")
def list_material_tags(db: Session = Depends(get_db)):
    """汇总全部素材标签，按使用次数降序返回，便于前端筛选。"""
    counter: dict = {}
    for (raw,) in db.query(Material.tags).all():
        for tag in _load_tags(raw):
            counter[tag] = counter.get(tag, 0) + 1
    ordered = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    return [tag for tag, _ in ordered]


@router.get("/{material_id}", response_model=MaterialOut, summary="查询素材详情")
def get_material(material_id: int, db: Session = Depends(get_db)):
    return _to_out(_get_or_404(material_id, db))


@router.put("/{material_id}", response_model=MaterialOut, summary="修改素材信息")
def update_material(material_id: int, payload: MaterialUpdate, db: Session = Depends(get_db)):
    """修改素材信息：仅更新请求中传入的字段，tags 传入即整组覆盖。"""
    material = _get_or_404(material_id, db)
    data = payload.model_dump(exclude_unset=True)

    if data.get("name") is not None:
        material.name = data["name"][:120]
    if data.get("description") is not None:
        material.description = data["description"]
    if data.get("category") is not None:
        material.category = data["category"][:60]
    if data.get("tags") is not None:
        material.tags = _dump_tags(data["tags"])

    db.commit()
    db.refresh(material)
    return _to_out(material)


@router.put("/{material_id}/tags", response_model=MaterialOut, summary="手动修改素材标签")
def update_material_tags(
    material_id: int,
    payload: MaterialTagUpdate,
    db: Session = Depends(get_db),
):
    """手动修改标签：传入完整标签列表，覆盖原标签。"""
    material = _get_or_404(material_id, db)
    material.tags = _dump_tags(payload.tags)
    db.commit()
    db.refresh(material)
    return _to_out(material)


@router.post(
    "/{material_id}/tags/generate",
    response_model=MaterialOut,
    summary="重新自动生成素材标签",
)
def regenerate_material_tags(material_id: int, db: Session = Depends(get_db)):
    """对已有素材重新跑一次自动标签生成（会覆盖手动标签）。"""
    material = _get_or_404(material_id, db)
    try:
        path = storage.resolve_static_url(material.image_url)
        image = storage.load_image_file(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    material.tags = _dump_tags(material_tags.generate_tags(image))
    db.commit()
    db.refresh(material)
    return _to_out(material)


@router.delete("/{material_id}", summary="删除素材")
def delete_material(material_id: int, db: Session = Depends(get_db)):
    """删除素材记录，并尽力删除对应图片文件。"""
    material = _get_or_404(material_id, db)
    image_url = material.image_url

    db.delete(material)
    db.commit()

    if image_url:
        try:
            storage.resolve_static_url(image_url).unlink(missing_ok=True)
        except ValueError:
            pass

    return {"message": "素材已删除", "material_id": material_id}
