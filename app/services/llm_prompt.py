"""提示词解析与拼装。

流程：
    用户一句话 → DeepSeek 输出结构化设计单（JSON）→ 固定模板拼装正向 / 负向提示词。

设计原则：
    - LLM 只负责“填槽位”，最终提示词由本模块的模板决定，避免每次生成风格漂移；
    - 未配置 DeepSeek 或调用失败时，用关键词启发式兜底，接口不报错；
    - 输出模式分 lineart（可解析、可开版）与 concept（给客户看的效果图）。
"""
import json
import logging
from typing import Dict, List, Optional

from ..config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    LLM_PROMPT_ENABLED,
    LLM_REQUEST_TIMEOUT,
)
from .http_client import HttpClientError, post_json

logger = logging.getLogger(__name__)

_SHOE_TYPES = ["跑鞋", "板鞋", "老爹鞋", "马丁靴", "帆布鞋", "篮球鞋", "其他"]
_VIEWS = ["正交俯视", "侧视", "三分之四侧视"]
_DEFAULT_COMPONENTS = ["鞋头", "鞋舌", "鞋眼片", "侧帮", "后跟", "领口"]

# 与 docs/shoe-upper-prompt-library.md 保持一致的工程线稿基底
_LINEART_POSITIVE = (
    "鞋面裁片展开工程图，所有裁片从鞋楦上完全分离、平铺、互不重叠，"
    "按鞋头、鞋舌、鞋眼片、侧帮、后跟、领口分片排列；左侧可保留一只鞋面俯视轮廓作为参考；"
    "正交俯视，纯白背景，纯黑工程制图线，线宽均匀，轮廓闭合；"
    "画出对位缺口、缝份、折线和冲孔；没有组装好的鞋，没有立体鞋模，没有阴影，"
    "没有文字，没有logo，CAD纸样风格。"
)
_LINEART_NEGATIVE = (
    "3D渲染，立体鞋模，透视，等轴测，摄影，产品照片，人物，脚，人台，阴影，高光，反光，"
    "渐变，填充色，彩色，皮革纹理，布料纹理，背景，地面，场景，噪点，模糊，低分辨率，"
    "断线，开口轮廓，重复线条，杂乱线条，多余鞋带，水印，logo，品牌名，签名，边框，"
    "文字，字母，数字，裁切，成鞋，组装好的鞋，文具，铅笔，钢笔，桌面，纸张纹理。"
)
_CONCEPT_POSITIVE = (
    "专业鞋类产品摄影，一双{shoe_type}，{view}，{materials}，{palette}配色，"
    "纯白无缝背景，柔和棚拍光，真实材质细节，鞋底纹路清晰，鞋型比例准确，"
    "商业广告级，8K超清，画面干净通透，无文字，无水印。"
)
_CONCEPT_NEGATIVE = (
    "塑料感，3D渲染感，畸形鞋型，左右不对称，多余鞋带，人物，脚，杂乱背景，"
    "阴影过重，噪点，模糊，低分辨率，水印，文字，logo，裁切。"
)

_LINEART_HINTS = ("线稿", "纸样", "cad", "展开", "裁片", "工程图", "开版", "技术图", "bom", "工艺单")
_CONCEPT_HINTS = ("效果图", "摄影", "海报", "上脚", "配色", "材质", "渲染", "实拍", "产品图", "好看")
_COLOR_WORDS = [
    "米白", "奶油", "藏青", "卡其", "黑", "白", "灰", "银", "红", "橙",
    "黄", "绿", "蓝", "紫", "粉", "棕", "金",
]
_MATERIAL_WORDS = ["网布", "飞织", "热熔膜", "超纤", "皮革", "麂皮", "帆布", "TPU", "反光", "针织"]

_SYSTEM_PROMPT = """你是鞋类设计需求解析器。把用户的一句话解析成 JSON，只输出 JSON，不要解释。
字段定义：
- shoe_type：跑鞋 / 板鞋 / 老爹鞋 / 马丁靴 / 帆布鞋 / 篮球鞋 / 其他
- view：正交俯视 / 侧视 / 三分之四侧视
- output_mode：lineart 或 concept。用户提到线稿、纸样、CAD、展开、裁片、工程图、开版、BOM 时用 lineart；提到效果图、摄影、海报、上色、材质、配色时用 concept；无法判断时用 lineart
- components：字符串数组，从 鞋头、鞋舌、鞋眼片、侧帮、后跟、领口、鞋带、鞋底 中选择
- crafts：字符串数组，从 车线、冲孔、缝份、包边、对位缺口、折线、压胶 中选择
- materials：字符串数组，如 网布、热熔膜、超纤、皮革、帆布、飞织
- palette：字符串数组，中文颜色词
- negative：字符串数组，额外不希望出现的元素
- extra：一句补充描述，没有就留空
用户没提到的字段，根据鞋型给合理默认值，不要编造品牌名。"""


def parse_brief(
    text: str, style: str = "", output_mode: str = "auto"
) -> Dict:
    """解析用户描述，返回结构化设计单。"""
    brief = _heuristic_brief(text, style, output_mode)

    if not (LLM_PROMPT_ENABLED and DEEPSEEK_API_KEY):
        brief["source"] = "heuristic"
        return brief

    try:
        llm_brief = _call_deepseek(text, style, output_mode)
        merged = _merge_brief(brief, llm_brief)
        if output_mode in ("lineart", "concept"):
            merged["output_mode"] = output_mode
        merged["source"] = "deepseek"
        return merged
    except Exception as exc:  # 结构化失败不能阻断生成
        logger.warning("DeepSeek 提示词解析失败，使用关键词兜底：%s", exc)
        brief["source"] = "heuristic"
        return brief


def build_prompts(brief: Dict, width: int = 1024, height: int = 1024) -> tuple:
    """根据设计单拼装 (正向提示词, 负向提示词, 尺寸)。"""
    shoe_type = brief.get("shoe_type") or "运动鞋"
    view = brief.get("view") or "侧视"
    components = brief.get("components") or []
    crafts = brief.get("crafts") or []
    materials = brief.get("materials") or []
    palette = brief.get("palette") or []
    extra = (brief.get("extra") or "").strip()
    mode = brief.get("output_mode") or "lineart"

    if mode == "concept":
        positive = _CONCEPT_POSITIVE.format(
            shoe_type=shoe_type,
            view="侧面视角" if view == "正交俯视" else view,
            materials="、".join(materials[:4]) or "真实鞋面材质",
            palette="、".join(palette[:3]) or "低饱和",
        )
        negative = _CONCEPT_NEGATIVE
    else:
        positive = _LINEART_POSITIVE
        details = []
        if shoe_type and shoe_type != "其他":
            details.append(f"鞋型：{shoe_type}")
        if view:
            details.append(f"视角：{view}")
        if components:
            details.append(f"重点裁片：{'、'.join(components[:8])}")
        if crafts:
            details.append(f"工艺细节：{'、'.join(crafts[:6])}")
        if details:
            positive = f"{positive} {'；'.join(details)}。"
        negative = _LINEART_NEGATIVE

    if extra:
        positive = f"{positive} {extra}。"
    extra_negative = [item for item in brief.get("negative") or [] if item]
    if extra_negative:
        negative = f"{negative} {'，'.join(extra_negative)}。"

    size = f"{int(width)}x{int(height)}"
    return positive, negative, size


# ---------------- DeepSeek ----------------
def _call_deepseek(text: str, style: str, output_mode: str) -> Dict:
    user_prompt = (
        f"用户描述：{text}\n"
        f"风格补充：{style or '无'}\n"
        f"期望输出模式：{output_mode if output_mode in ('lineart', 'concept') else '由你判断'}"
    )
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 700,
        "response_format": {"type": "json_object"},
    }
    url = f"{DEEPSEEK_BASE_URL}/chat/completions"

    try:
        data = post_json(
            url,
            payload,
            headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}"},
            timeout=LLM_REQUEST_TIMEOUT,
        )
    except HttpClientError as exc:
        # 部分账号 / 模型不支持 response_format，去掉后重试一次
        if exc.status in (400, 422):
            payload.pop("response_format", None)
            data = post_json(
                url,
                payload,
                headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}"},
                timeout=LLM_REQUEST_TIMEOUT,
            )
        else:
            raise

    content = (
        data.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
    )
    parsed = _extract_json(content)
    if not isinstance(parsed, dict):
        raise ValueError("DeepSeek 未返回 JSON 对象")
    return parsed


def _extract_json(content: str) -> Optional[Dict]:
    """兼容 ```json 代码块与前后多余文字。"""
    text = (content or "").strip()
    if text.startswith("```"):
        text = text.split("```")[1] if "```" in text[3:] else text[3:]
        text = text.replace("json", "", 1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


# ---------------- 启发式兜底 ----------------
def _heuristic_brief(text: str, style: str, output_mode: str) -> Dict:
    source_text = f"{text} {style}".strip()
    lower = source_text.lower()

    mode = output_mode if output_mode in ("lineart", "concept") else "lineart"
    if output_mode == "auto":
        if any(keyword in lower for keyword in _LINEART_HINTS):
            mode = "lineart"
        elif any(keyword in lower for keyword in _CONCEPT_HINTS):
            mode = "concept"

    shoe_type = "其他"
    for name, keywords in {
        "老爹鞋": ("老爹", "厚底"),
        "马丁靴": ("马丁", "靴"),
        "帆布鞋": ("帆布",),
        "板鞋": ("板鞋", "滑板"),
        "跑鞋": ("跑鞋", "跑步", "慢跑", "网面", "运动鞋"),
        "篮球鞋": ("篮球",),
    }.items():
        if any(keyword in source_text for keyword in keywords):
            shoe_type = name
            break

    if "俯视" in source_text or "展开" in source_text or "平铺" in source_text:
        view = "正交俯视"
    elif "三分之四" in source_text or "45度" in source_text:
        view = "三分之四侧视"
    else:
        view = "侧视"

    palette = _match_words(source_text, _COLOR_WORDS, 3) if mode == "concept" else []
    materials = _match_words(source_text, _MATERIAL_WORDS, 4)
    crafts = [word for word in ("车线", "冲孔", "缝份", "包边", "对位缺口", "折线", "压胶") if word in source_text]

    return {
        "shoe_type": shoe_type,
        "view": view,
        "output_mode": mode,
        "components": list(_DEFAULT_COMPONENTS),
        "crafts": crafts or ["车线"],
        "materials": materials or ["网布"],
        "palette": palette,
        "negative": [],
        "extra": text.strip()[:80],
        "source": "heuristic",
    }


def _merge_brief(base: Dict, llm_brief: Dict) -> Dict:
    """以 LLM 结果为主，缺失字段沿用启发式默认值。"""
    merged = dict(base)
    for key in ("shoe_type", "view", "output_mode", "extra"):
        value = llm_brief.get(key)
        if isinstance(value, str) and value.strip():
            merged[key] = value.strip()

    if merged.get("output_mode") not in ("lineart", "concept"):
        merged["output_mode"] = base["output_mode"]
    if merged.get("view") not in _VIEWS:
        merged["view"] = base["view"]
    if merged.get("shoe_type") not in _SHOE_TYPES:
        merged["shoe_type"] = base["shoe_type"]

    for key, limit in (("components", 8), ("crafts", 6), ("materials", 4), ("palette", 3), ("negative", 6)):
        values = _as_list(llm_brief.get(key), limit)
        if values:
            merged[key] = values

    return merged


def _as_list(value, limit: int) -> List[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    result: List[str] = []
    for item in value:
        text = str(item).strip()
        if text and text not in result:
            result.append(text[:24])
        if len(result) >= limit:
            break
    return result


def _match_words(text: str, words: List[str], limit: int) -> List[str]:
    """按词长优先匹配，避免“米白”又被拆出“白”。"""
    remaining = text
    matched: List[str] = []
    for word in sorted(words, key=len, reverse=True):
        if word in remaining:
            matched.append(word)
            remaining = remaining.replace(word, "")
        if len(matched) >= limit:
            break
    return matched
