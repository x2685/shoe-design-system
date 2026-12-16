"""鞋面生成接口：文生鞋面、图生鞋面（支持多候选与真实模型降级）。"""
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import GENERATED_DIR, UPLOAD_DIR
from ..database import get_db
from ..models import DesignRecord
from ..schemas import GenerateResponse, TextGenerateRequest
from ..services import image_model, storage

router = APIRouter(prefix="/generate", tags=["鞋面生成"])


def _build_message(outcome: image_model.GenerationOutcome) -> str:
    """根据 provider 与降级状态生成可读提示。"""
    if outcome.fallback:
        return f"真实模型调用失败，已退回占位图：{outcome.fallback_reason}"
    if outcome.provider == "mock":
        return "未配置真实图像模型，已返回占位图；在 .env 设置 IMAGE_PROVIDER=siliconflow 并填写 Key 后生效"
    return f"鞋面生成成功（{outcome.model}）"


def _save_images(outcome: image_model.GenerationOutcome, prefix: str):
    return [
        storage.save_pil_image(image, GENERATED_DIR, prefix=prefix)
        for image in outcome.images
    ]


@router.post("/text", response_model=GenerateResponse, summary="文生鞋面（文本→鞋面线稿）")
def generate_from_text(payload: TextGenerateRequest, db: Session = Depends(get_db)):
    """接收文本描述，先结构化解析，再调用图像模型生成鞋面图并记录。"""
    outcome = image_model.generate_upper_from_text(
        payload.prompt,
        style=payload.style,
        width=payload.width,
        height=payload.height,
        count=payload.count,
        output_mode=payload.output_mode,
        negative_prompt=payload.negative_prompt,
    )
    image_urls = _save_images(outcome, prefix="text")
    if not image_urls:
        raise HTTPException(status_code=502, detail="图像生成失败：没有返回图片")

    # 设计记录保留第一张，其余候选文件同样落盘，供前端展示
    record = DesignRecord(
        project_id=payload.project_id,
        kind="text",
        prompt=payload.prompt,
        output_image=image_urls[0],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return GenerateResponse(
        record_id=record.id,
        kind="text",
        image_url=image_urls[0],
        images=image_urls,
        provider=outcome.provider,
        model=outcome.model,
        prompt_used=outcome.prompt_used,
        negative_prompt=outcome.negative_prompt,
        fallback=outcome.fallback or outcome.provider == "mock",
        fallback_reason=outcome.fallback_reason,
        message=_build_message(outcome),
    )


@router.post("/image", response_model=GenerateResponse, summary="图生鞋面（参考图+指令→草图）")
def generate_from_image(
    file: UploadFile = File(..., description="参考图片"),
    instruction: str = Form(..., min_length=2, description="修改指令"),
    project_id: Optional[int] = Form(None, description="关联项目 ID"),
    count: int = Form(1, ge=1, le=4, description="候选图片数量"),
    output_mode: str = Form(
        "auto",
        pattern="^(auto|lineart|concept)$",
        description="输出模式：lineart / concept / auto",
    ),
    negative_prompt: str = Form(
        "",
        max_length=500,
        description="自定义负向提示词，留空使用模板自动生成值",
    ),
    db: Session = Depends(get_db),
):
    """接收参考图片与修改指令，调用图像编辑模型返回鞋面图并记录。"""
    try:
        source = storage.load_upload_image(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    source_url = storage.save_pil_image(source, UPLOAD_DIR, prefix="ref")
    outcome = image_model.generate_upper_from_image(
        source,
        instruction,
        count=count,
        output_mode=output_mode,
        negative_prompt=negative_prompt,
    )
    image_urls = _save_images(outcome, prefix="img2img")
    if not image_urls:
        raise HTTPException(status_code=502, detail="图像生成失败：没有返回图片")

    record = DesignRecord(
        project_id=project_id,
        kind="image",
        instruction=instruction,
        input_image=source_url,
        output_image=image_urls[0],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return GenerateResponse(
        record_id=record.id,
        kind="image",
        image_url=image_urls[0],
        images=image_urls,
        input_image_url=source_url,
        provider=outcome.provider,
        model=outcome.model,
        prompt_used=outcome.prompt_used,
        negative_prompt=outcome.negative_prompt,
        fallback=outcome.fallback or outcome.provider == "mock",
        fallback_reason=outcome.fallback_reason,
        message=_build_message(outcome),
    )
