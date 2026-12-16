"""图像生成 provider 适配层。

约定：
    - 上层只依赖 BaseImageProvider 的两个方法，返回 List[PIL.Image]；
    - 硅基流动返回的图片 URL 只有 1 小时有效期，这里下载后立即转为 PIL 对象；
    - 未配置 IMAGE_PROVIDER 时使用 MockProvider，保证项目可以离线启动。
"""
import base64
import io
import json
import logging
import random
from dataclasses import dataclass
from typing import List, Optional

from PIL import Image

from ..config import (
    ARK_API_KEY,
    ARK_BASE_URL,
    ARK_IMAGE_MODEL,
    ARK_IMAGE_SIZE,
    ARK_WATERMARK,
    IMAGE_PROVIDER,
    IMAGE_REQUEST_TIMEOUT,
    SILICONFLOW_API_KEY,
    SILICONFLOW_BASE_URL,
    SILICONFLOW_DISABLE_WATERMARK,
    SILICONFLOW_EDIT_MODEL,
    SILICONFLOW_IMAGE_SIZE,
    SILICONFLOW_TEXT2IMAGE_MODEL,
)
from ..utils.images import limit_image_size
from .http_client import HttpClientError, download_bytes, post_json
from . import placeholder_image

logger = logging.getLogger(__name__)

# 各模型推荐的出图尺寸（比例越接近越不容易变形）
_KOLORS_SIZES = ["1024x1024", "960x1280", "768x1024", "720x1440", "720x1280"]
_QWEN_SIZES = [
    "1328x1328", "1472x1140", "1140x1472",
    "1664x928", "928x1664", "1584x1056", "1056x1584",
]


class ImageProviderError(RuntimeError):
    """图像生成失败，message 可直接展示给前端。"""

    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


@dataclass
class GenerationResult:
    images: List[Image.Image]
    provider: str
    model: str
    seed: Optional[int] = None


def _image_to_data_uri(image: Image.Image) -> str:
    """转为火山 / 硅基都接受的 base64 data URI。"""
    source = limit_image_size(image.convert("RGB"), 1400)
    buffer = io.BytesIO()
    source.save(buffer, format="PNG", optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


class BaseImageProvider:
    name = "base"

    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        raise NotImplementedError

    def image_to_image(
        self,
        source: Image.Image,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        raise NotImplementedError


# ---------------- 硅基流动 ----------------
class SiliconFlowProvider(BaseImageProvider):
    name = "siliconflow"

    def __init__(self) -> None:
        if not SILICONFLOW_API_KEY:
            raise ImageProviderError(
                "未配置 SILICONFLOW_API_KEY，请在项目根目录 .env 中填写后重启后端"
            )
        self.api_key = SILICONFLOW_API_KEY

    # -- 公共 --
    def _headers(self) -> dict:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if SILICONFLOW_DISABLE_WATERMARK:
            # 本项目的输出会继续做线稿净化 / 矢量化，属于下游处理场景
            headers["X-Enable-Watermark"] = "0"
        return headers

    def _post(self, payload: dict) -> dict:
        url = f"{SILICONFLOW_BASE_URL}/images/generations"
        try:
            return post_json(
                url, payload, headers=self._headers(), timeout=IMAGE_REQUEST_TIMEOUT
            )
        except HttpClientError as exc:
            raise ImageProviderError(self._friendly_message(exc), exc.status) from exc

    @staticmethod
    def _friendly_message(exc: HttpClientError) -> str:
        if exc.status == 401:
            return "硅基流动 API Key 无效或已过期，请检查 .env 中的 SILICONFLOW_API_KEY"
        if exc.status == 403:
            return "当前 API Key 无权访问该模型，请检查模型是否已开通"
        if exc.status == 404:
            return "图像模型不存在或已下线，请在模型广场确认模型 ID"
        if exc.status == 429:
            return "请求过于频繁（限流），请稍后重试或降低候选数量"
        if exc.status in (400, 422):
            return f"图像接口参数不合法：{exc.body or exc}"
        return f"图像生成失败：{exc}"

    # -- 尺寸 --
    @staticmethod
    def _parse_size(size: Optional[str]) -> tuple:
        try:
            width, height = [int(part) for part in str(size).lower().replace("*", "x").split("x")]
            if width > 0 and height > 0:
                return width, height
        except (TypeError, ValueError):
            pass
        return 1024, 1024

    def _resolve_size(self, size: Optional[str], model: str) -> Optional[str]:
        """把请求尺寸映射到模型推荐尺寸；编辑模型不需要该字段。"""
        if "Edit" in model:
            return None

        width, height = self._parse_size(size or SILICONFLOW_IMAGE_SIZE)
        target_ratio = width / height
        target_area = width * height

        if "Kolors" in model:
            presets = _KOLORS_SIZES
        elif "Qwen-Image" in model:
            presets = _QWEN_SIZES
        else:
            return f"{width}x{height}"

        def score(preset: str) -> float:
            preset_w, preset_h = self._parse_size(preset)
            ratio_gap = abs(preset_w / preset_h - target_ratio)
            area_gap = abs(preset_w * preset_h - target_area) / max(1, target_area)
            return ratio_gap + area_gap * 0.12

        return min(presets, key=score)

    # -- 请求构造 --
    def _text_payload(
        self, prompt: str, negative_prompt: str, size: Optional[str], seed: int, count: int
    ) -> dict:
        model = SILICONFLOW_TEXT2IMAGE_MODEL
        payload = {
            "model": model,
            "prompt": prompt,
            "negative_prompt": negative_prompt or "",
            "image_size": self._resolve_size(size, model),
            "batch_size": count,
            "seed": seed,
            "num_inference_steps": 25,
        }
        if "Kolors" in model:
            payload["guidance_scale"] = 7.5
        if "Qwen-Image" in model and "Edit" not in model:
            payload["cfg"] = 4.0
            payload["num_inference_steps"] = 50
        return {k: v for k, v in payload.items() if v is not None}

    def _image_payload(
        self,
        source: Image.Image,
        prompt: str,
        negative_prompt: str,
        size: Optional[str],
        seed: int,
    ) -> dict:
        model = SILICONFLOW_EDIT_MODEL
        payload = {
            "model": model,
            "prompt": prompt,
            "image": self._to_data_uri(source),
            "seed": seed,
            "num_inference_steps": 30,
            "cfg": 4.0,
        }
        # Qwen-Image-Edit 不支持 negative_prompt，避免接口 400
        if "Edit" not in model:
            payload["negative_prompt"] = negative_prompt or ""
        resolved = self._resolve_size(size, model)
        if resolved:
            payload["image_size"] = resolved
        return payload

    @staticmethod
    def _to_data_uri(image: Image.Image) -> str:
        return _image_to_data_uri(image)

    # -- 响应解析 --
    def _collect(self, data: dict, model: str, seed: int) -> GenerationResult:
        raw_items = data.get("images") or data.get("data") or []
        images: List[Image.Image] = []

        for item in raw_items:
            if isinstance(item, str):
                image = self._download(item)
            elif isinstance(item, dict):
                base64_data = item.get("b64_json") or item.get("base64")
                if base64_data:
                    image = Image.open(io.BytesIO(base64.b64decode(base64_data))).convert("RGB")
                else:
                    url = item.get("url") or item.get("image_url")
                    if not url:
                        continue
                    image = self._download(url)
            else:
                continue
            images.append(image)

        if not images:
            raise ImageProviderError("图像模型没有返回任何图片，请检查提示词或稍后重试")

        return GenerationResult(
            images=images,
            provider=self.name,
            model=model,
            seed=data.get("seed", seed),
        )

    def _download(self, url: str) -> Image.Image:
        try:
            raw = download_bytes(url, timeout=IMAGE_REQUEST_TIMEOUT, retries=2)
            return Image.open(io.BytesIO(raw)).convert("RGB")
        except HttpClientError as exc:
            raise ImageProviderError(f"生成成功但图片转存失败：{exc}") from exc

    # -- 对外方法 --
    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        count = max(1, min(int(count), 4))
        seed = int(seed or random.randint(1, 9_999_999_998))
        payload = self._text_payload(prompt, negative_prompt, size, seed, count)

        try:
            data = self._post(payload)
            return self._collect(data, payload["model"], seed)
        except ImageProviderError as exc:
            # 个别模型不支持 batch_size，退化为逐张请求
            if count == 1 or exc.status not in (400, 422):
                raise
            logger.info("模型不支持批量出图，改为逐张请求：%s", exc)
            images: List[Image.Image] = []
            for index in range(count):
                single = dict(payload)
                single["batch_size"] = 1
                single["seed"] = seed + index
                data = self._post(single)
                images.extend(self._collect(data, payload["model"], single["seed"]).images)
            return GenerationResult(images, self.name, payload["model"], seed)

    def image_to_image(
        self,
        source: Image.Image,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        # 编辑模型一次只出一张，多候选用不同 seed 循环请求
        count = max(1, min(int(count), 4))
        seed = int(seed or random.randint(1, 9_999_999_998))
        images: List[Image.Image] = []
        model = SILICONFLOW_EDIT_MODEL
        for index in range(count):
            payload = self._image_payload(
                source, prompt, negative_prompt, size, seed + index
            )
            data = self._post(payload)
            images.extend(self._collect(data, model, seed + index).images)
        return GenerationResult(images, self.name, model, seed)


# ---------------- 火山方舟（Doubao-Seedream） ----------------
class VolcengineProvider(BaseImageProvider):
    name = "volcengine"

    def __init__(self) -> None:
        if not ARK_API_KEY:
            raise ImageProviderError(
                "未配置 ARK_API_KEY，请在项目根目录 .env 中填写火山方舟 API Key"
            )
        self.api_key = ARK_API_KEY
        self.model = ARK_IMAGE_MODEL

    def _post(self, payload: dict) -> dict:
        try:
            return post_json(
                f"{ARK_BASE_URL}/images/generations",
                payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=IMAGE_REQUEST_TIMEOUT,
            )
        except HttpClientError as exc:
            raise ImageProviderError(self._friendly_message(exc), exc.status) from exc

    @staticmethod
    def _friendly_message(exc: HttpClientError) -> str:
        detail = ""
        try:
            body = json.loads(exc.body) if exc.body else {}
            detail = (
                body.get("error", {}).get("message")
                or body.get("message")
                or ""
            )
        except (ValueError, AttributeError):
            detail = ""

        if exc.status == 401:
            return "火山方舟 API Key 无效或已过期，请检查 .env 中的 ARK_API_KEY"
        if exc.status == 403:
            return "当前 API Key 无权调用该模型，请在开通管理页开通 Doubao-Seedream"
        if exc.status == 404:
            return "模型不存在或未开通，请检查 ARK_IMAGE_MODEL 与开通状态"
        if exc.status == 429:
            return "火山方舟触发限流，请稍后重试或减少候选数量"
        if exc.status in (400, 422):
            return f"火山方舟参数不合法：{detail or exc.body or exc}"
        return f"火山方舟图像生成失败：{detail or exc}"

    def _payload(self, prompt: str, image: Optional[Image.Image] = None) -> dict:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "size": ARK_IMAGE_SIZE,
            # 直接返回 base64，省一次下载，也避免 24 小时 URL 过期问题
            "response_format": "b64_json",
            "watermark": ARK_WATERMARK,
        }
        if image is not None:
            payload["image"] = _image_to_data_uri(image)
        return payload

    def _collect(self, data: dict) -> List[Image.Image]:
        images: List[Image.Image] = []
        for item in data.get("data") or []:
            if not isinstance(item, dict):
                continue
            encoded = item.get("b64_json")
            url = item.get("url")
            if encoded:
                try:
                    images.append(
                        Image.open(io.BytesIO(base64.b64decode(encoded))).convert("RGB")
                    )
                except Exception as exc:  # 单张解码失败不阻断其他候选
                    logger.warning("火山方舟返回的 base64 图片解析失败：%s", exc)
            elif url:
                try:
                    raw = download_bytes(url, timeout=IMAGE_REQUEST_TIMEOUT, retries=2)
                    images.append(Image.open(io.BytesIO(raw)).convert("RGB"))
                except Exception as exc:
                    logger.warning("火山方舟返回的图片下载失败：%s", exc)
        if not images:
            raise ImageProviderError("火山方舟没有返回可用图片，请检查提示词或稍后重试")
        return images

    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        # Seedream 4.0 不支持 negative_prompt，负向约束已写在正向提示词里
        count = max(1, min(int(count), 4))
        images: List[Image.Image] = []
        for _ in range(count):
            data = self._post(self._payload(prompt))
            images.extend(self._collect(data))
        return GenerationResult(images, self.name, self.model, seed)

    def image_to_image(
        self,
        source: Image.Image,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        count = max(1, min(int(count), 4))
        images: List[Image.Image] = []
        for _ in range(count):
            data = self._post(self._payload(prompt, image=source))
            images.extend(self._collect(data))
        return GenerationResult(images, self.name, self.model, seed)


# ---------------- 本地占位 ----------------
class MockProvider(BaseImageProvider):
    name = "mock"

    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        width, height = SiliconFlowProvider._parse_size(size or SILICONFLOW_IMAGE_SIZE)
        images = [
            placeholder_image.placeholder_text(prompt, "", width, height, index + 1)
            for index in range(max(1, min(int(count), 4)))
        ]
        return GenerationResult(images, self.name, "placeholder", seed)

    def image_to_image(
        self,
        source: Image.Image,
        prompt: str,
        negative_prompt: str = "",
        size: Optional[str] = None,
        seed: Optional[int] = None,
        count: int = 1,
    ) -> GenerationResult:
        images = [
            placeholder_image.placeholder_from_image(source, prompt, index + 1)
            for index in range(max(1, min(int(count), 4)))
        ]
        return GenerationResult(images, self.name, "placeholder", seed)


# ---------------- 工厂 ----------------
def get_provider() -> BaseImageProvider:
    """按 IMAGE_PROVIDER 返回 provider；缺少 Key 时抛出可读异常。"""
    if IMAGE_PROVIDER in ("volcengine", "ark", "doubao"):
        return VolcengineProvider()
    if IMAGE_PROVIDER in ("siliconflow", "silicon", "sf"):
        return SiliconFlowProvider()
    return MockProvider()
