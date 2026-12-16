"""Pillow / OpenCV 通用工具函数。"""
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageFont

# 常见中文字体路径，按顺序尝试（覆盖 Windows / Linux）
_FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size: int):
    """加载可显示中文的字体，找不到时退回 Pillow 默认字体。"""
    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def font_size_of(font, fallback: int) -> int:
    """安全获取字体字号（默认位图字体可能没有 size 属性）。"""
    return int(getattr(font, "size", fallback) or fallback)


def limit_image_size(image: Image.Image, max_side: int) -> Image.Image:
    """按比例缩放，使最大边长不超过 max_side。"""
    width, height = image.size
    longest = max(width, height)
    if longest <= max_side:
        return image
    scale = max_side / longest
    return image.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.LANCZOS)


def hex_to_rgb(color: str) -> Tuple[int, int, int]:
    """把 #RRGGBB 颜色转成 (r, g, b) 元组。"""
    color = color.lstrip("#")
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


def pil_to_bgr(image: Image.Image) -> np.ndarray:
    """PIL(RGB) 转 OpenCV(BGR) 数组。"""
    import cv2

    rgb = np.array(image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
