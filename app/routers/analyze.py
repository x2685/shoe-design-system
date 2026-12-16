"""工艺解析接口：裁片、车线、冲孔识别并输出标注图与几何坐标。"""
import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import ANALYZED_DIR, UPLOAD_DIR
from ..database import get_db
from ..models import AnalysisRecord, Project
from ..schemas import AnalysisResponse, AnalyzeFromUrlRequest
from ..services import craft_analysis, storage

router = APIRouter(prefix="/analyze", tags=["工艺解析"])


@router.post("", response_model=AnalysisResponse, summary="上传图片进行工艺解析")
def analyze_image(
    file: UploadFile = File(..., description="鞋面图片"),
    project_id: Optional[int] = Form(None, description="关联项目 ID"),
    db: Session = Depends(get_db),
):
    """传入鞋面图片，识别裁片 / 车线 / 冲孔，返回标注图、工艺文字与多边形坐标。"""
    try:
        source = storage.load_upload_image(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    source_url = storage.save_pil_image(source, UPLOAD_DIR, prefix="analyze_src")
    return _run_analysis(source, source_url, project_id, db)


@router.post(
    "/from-url",
    response_model=AnalysisResponse,
    summary="按图片 URL 进行工艺解析",
)
def analyze_from_url(payload: AnalyzeFromUrlRequest, db: Session = Depends(get_db)):
    """对已存在的图片 URL（如刚生成的鞋面图）做工艺解析，避免前端重复上传。"""
    try:
        path = storage.resolve_static_url(payload.image_url)
        source = storage.load_image_file(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return _run_analysis(source, payload.image_url, payload.project_id, db)


def _run_analysis(source, source_url: str, project_id: Optional[int], db: Session) -> dict:
    """执行解析、保存标注图与记录，并在关联项目时同步最近一次结果。"""
    try:
        annotated, result = craft_analysis.analyze_upper(source)
    except Exception as exc:  # 识别异常统一返回 500，便于前端提示
        raise HTTPException(status_code=500, detail=f"工艺解析失败：{exc}") from exc

    annotated_url = storage.save_pil_image(annotated, ANALYZED_DIR, prefix="annotated")
    result["source_image_url"] = source_url
    result["annotated_image_url"] = annotated_url

    result_json = json.dumps(result, ensure_ascii=False)
    record = AnalysisRecord(
        project_id=project_id,
        source_image=source_url,
        annotated_image=annotated_url,
        result_json=result_json,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    result["analysis_id"] = record.id

    # 若关联项目，同步保存最近一次解析结果，方便“保存项目”直接可用
    if project_id is not None:
        project = db.query(Project).filter(Project.id == project_id).first()
        if project:
            project.craft_result = result_json
            project.cover_image = project.cover_image or annotated_url
            db.commit()

    return result
