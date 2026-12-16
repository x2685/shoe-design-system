"""鞋面图像生成服务。

真实模型优先（硅基流动），未配置或调用失败时自动退回本地占位实现，
保证接口永远可用、前端不会因为没配 Key 直接报错。
"""
import logging
from dataclasses import dataclass, field
from typing import Dict, List

from PIL import Image

from ..config import IMAGE_CLEAN_LINE_ART
from . import image_provider, line_art, llm_prompt, placeholder_image

logger = logging.getLogger(__name__)


@dataclass
class GenerationOutcome:
    """一次生成任务的完整结果，供路由层落库与回显。"""

    images: List[Image.Image]
    provider: str
    model: str
    prompt_used: str
    negative_prompt: str
    brief: Dict = field(default_factory=dict)
    seed: int = 0
    fallback: bool = False
    fallback_reason: str = ""


def generate_upper_from_text(
    prompt: str,
    style: str = "",
    width: int = 1024,
    height: int = 1024,
    count: int = 1,
    output_mode: str = "auto",
    negative_prompt: str = "",
) -> GenerationOutcome:
    """文生鞋面：结构化提示词 → 真实模型 → 线稿净化。"""
    brief = llm_prompt.parse_brief(prompt, style=style, output_mode=output_mode)
    positive, auto_negative, size = llm_prompt.build_prompts(brief, width, height)
    negative = (negative_prompt or "").strip() or auto_negative
    count = max(1, min(int(count), 4))

    fallback_reason = ""
    try:
        provider = image_provider.get_provider()
        result = provider.text_to_image(positive, negative, size, None, count)
    except Exception as exc:
        logger.warning("真实图像模型不可用，退回占位实现：%s", exc)
        fallback_reason = str(exc)
        provider = image_provider.MockProvider()
        result = provider.text_to_image(positive, negative, size, None, count)

    return GenerationOutcome(
        images=[_postprocess(image, brief) for image in result.images],
        provider=result.provider,
        model=result.model,
        prompt_used=positive,
        negative_prompt=negative,
        brief=brief,
        seed=int(result.seed or 0),
        fallback=bool(fallback_reason),
        fallback_reason=fallback_reason,
    )


def generate_upper_from_image(
    source: Image.Image,
    instruction: str,
    width: int = 1024,
    height: int = 1024,
    count: int = 1,
    output_mode: str = "auto",
    negative_prompt: str = "",
) -> GenerationOutcome:
    """图生鞋面：参考图 + 指令 → 真实编辑模型 → 线稿净化。"""
    brief = llm_prompt.parse_brief(instruction, output_mode=output_mode)
    positive, auto_negative, size = llm_prompt.build_prompts(brief, width, height)
    negative = (negative_prompt or "").strip() or auto_negative
    positive = f"{positive} 修改要求：{instruction.strip()}。"
    count = max(1, min(int(count), 4))

    fallback_reason = ""
    try:
        provider = image_provider.get_provider()
        result = provider.image_to_image(source, positive, negative, size, None, count)
    except Exception as exc:
        logger.warning("真实图像模型不可用，退回占位实现：%s", exc)
        fallback_reason = str(exc)
        provider = image_provider.MockProvider()
        images = [
            placeholder_image.placeholder_from_image(source, instruction, index + 1)
            for index in range(count)
        ]
        return GenerationOutcome(
            images=[_postprocess(image, brief) for image in images],
            provider=provider.name,
            model="placeholder",
            prompt_used=positive,
            negative_prompt=negative,
            brief=brief,
            fallback=True,
            fallback_reason=fallback_reason,
        )

    return GenerationOutcome(
        images=[_postprocess(image, brief) for image in result.images],
        provider=result.provider,
        model=result.model,
        prompt_used=positive,
        negative_prompt=negative,
        brief=brief,
        seed=int(result.seed or 0),
        fallback=bool(fallback_reason),
        fallback_reason=fallback_reason,
    )


def _postprocess(image: Image.Image, brief: Dict) -> Image.Image:
    """线稿模式做纯黑白净化；概念图保持模型原样。"""
    rgb = image.convert("RGB")
    if brief.get("output_mode") == "lineart" and IMAGE_CLEAN_LINE_ART:
        try:
            return line_art.clean_line_art(rgb)
        except Exception:  # 净化失败不应让整次生成失败
            logger.exception("线稿净化失败，返回模型原图")
    return rgb
