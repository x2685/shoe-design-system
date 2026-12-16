"""项目基础管理接口：新建、保存、查询项目列表。"""
import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project
from ..schemas import (
    ProjectCreate,
    ProjectDetailOut,
    ProjectListOut,
    ProjectOut,
    ProjectUpdate,
    RecordOut,
)

router = APIRouter(prefix="/projects", tags=["项目管理"])


def _loads(text: Optional[str]):
    """安全解析数据库中的 JSON 文本。"""
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _to_out(project: Project) -> ProjectOut:
    """ORM 项目对象转响应模型。"""
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description or "",
        cover_image=project.cover_image or "",
        craft_result=_loads(project.craft_result),
        meta=_loads(project.meta),
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def _get_or_404(project_id: int, db: Session) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


@router.post("", response_model=ProjectOut, status_code=201, summary="新建项目")
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(
        name=payload.name,
        description=payload.description,
        cover_image=payload.cover_image,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _to_out(project)


@router.get("", response_model=ProjectListOut, summary="查询项目列表")
def list_projects(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query(None, description="按项目名称模糊搜索"),
    db: Session = Depends(get_db),
):
    query = db.query(Project)
    if keyword:
        query = query.filter(Project.name.like(f"%{keyword}%"))

    total = query.count()
    items = (
        query.order_by(Project.updated_at.desc(), Project.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ProjectListOut(
        total=total,
        page=page,
        page_size=page_size,
        items=[_to_out(p) for p in items],
    )


@router.get("/{project_id}", response_model=ProjectDetailOut, summary="查询项目详情")
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = _get_or_404(project_id, db)
    records = sorted(project.records, key=lambda r: r.id, reverse=True)[:50]
    base = _to_out(project)
    return ProjectDetailOut(
        **base.model_dump(),
        records=[RecordOut.model_validate(r) for r in records],
    )


@router.put("/{project_id}", response_model=ProjectOut, summary="保存（更新）项目")
def update_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)):
    """保存项目：仅更新请求中传入的字段。"""
    project = _get_or_404(project_id, db)
    data = payload.model_dump(exclude_unset=True)

    if data.get("name") is not None:
        project.name = data["name"]
    if data.get("description") is not None:
        project.description = data["description"]
    if data.get("cover_image") is not None:
        project.cover_image = data["cover_image"]
    if data.get("craft_result") is not None:
        project.craft_result = json.dumps(data["craft_result"], ensure_ascii=False)
    if data.get("meta") is not None:
        project.meta = json.dumps(data["meta"], ensure_ascii=False)

    db.commit()
    db.refresh(project)
    return _to_out(project)


@router.get(
    "/{project_id}/records",
    response_model=List[RecordOut],
    summary="查询项目的设计记录",
)
def list_project_records(project_id: int, db: Session = Depends(get_db)):
    project = _get_or_404(project_id, db)
    records = sorted(project.records, key=lambda r: r.id, reverse=True)
    return [RecordOut.model_validate(r) for r in records]


@router.delete("/{project_id}", summary="删除项目")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = _get_or_404(project_id, db)
    db.delete(project)
    db.commit()
    return {"message": "项目已删除", "project_id": project_id}
