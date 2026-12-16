"""占位图像实现：未配置真实模型时的本地降级输出。

只负责画出可辨认的鞋面示意，方便前端联调；
真实效果请配置 IMAGE_PROVIDER=siliconflow（见 .env.example）。
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from ..utils.images import font_size_of, limit_image_size, load_font


def placeholder_text(
    prompt: str,
    style: str = "",
    width: int = 1024,
    height: int = 1024,
    index: int = 1,
) -> Image.Image:
    """文生鞋面占位图：固定侧视轮廓 + 提示词回显。"""
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)

    _draw_shoe_upper(draw, width, height)

    title_font = load_font(max(18, width // 34))
    sub_font = load_font(max(14, width // 48))
    title_size = font_size_of(title_font, max(18, width // 34))

    title = _shorten(prompt, 26)
    subtitle = f"风格：{style or '默认'} · 候选 {index}"
    draw.text(
        (width * 0.05, height * 0.05),
        f"鞋面线稿 · {title}",
        fill="#222222",
        font=title_font,
    )
    draw.text(
        (width * 0.05, height * 0.05 + title_size * 1.6),
        subtitle,
        fill="#666666",
        font=sub_font,
    )
    draw.text(
        (width * 0.05, height * 0.93),
        "占位模型输出，请在 .env 配置 IMAGE_PROVIDER 后使用真实模型",
        fill="#999999",
        font=sub_font,
    )
    return canvas


def placeholder_from_image(
    source: Image.Image, instruction: str, index: int = 1
) -> Image.Image:
    """图生鞋面占位图：Canny 描边反色，仅用于链路联调。"""
    src = limit_image_size(source.convert("RGB"), 1400)
    arr = np.array(src)
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(gray, 60, 160)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)

    line_art = cv2.bitwise_not(edges)
    canvas = Image.fromarray(line_art, mode="L").convert("RGB")
    draw = ImageDraw.Draw(canvas)
    font = load_font(max(14, canvas.width // 50))
    draw.text(
        (canvas.width * 0.04, canvas.height * 0.94),
        f"修改指令：{_shorten(instruction, 30)}（占位处理 · 候选 {index}）",
        fill="#666666",
        font=font,
    )
    return canvas


def _shorten(text: str, limit: int) -> str:
    text = (text or "").strip().replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _shoe_outline_points(width: int, height: int):
    """鞋面侧视轮廓关键点（归一化后转像素）。"""
    base = [
        (0.06, 0.74), (0.05, 0.68), (0.09, 0.63), (0.16, 0.61),
        (0.23, 0.60), (0.30, 0.57), (0.36, 0.51), (0.44, 0.47),
        (0.53, 0.45), (0.62, 0.45), (0.70, 0.47), (0.76, 0.43),
        (0.80, 0.38), (0.84, 0.40), (0.88, 0.46), (0.92, 0.54),
        (0.95, 0.62), (0.97, 0.70), (0.97, 0.76), (0.93, 0.80),
        (0.85, 0.82), (0.30, 0.83), (0.12, 0.82), (0.07, 0.79),
    ]
    return [(int(x * width), int(y * height)) for x, y in base]


def _draw_shoe_upper(draw: ImageDraw.ImageDraw, width: int, height: int) -> None:
    """绘制简化的鞋面侧视线稿，用于占位展示。"""
    pts = _shoe_outline_points(width, height)
    draw.polygon(pts, outline="#1a1a1a")
    draw.line(
        pts + [pts[0]], fill="#1a1a1a", width=max(3, width // 240), joint="curve"
    )

    sole_y = int(height * 0.80)
    draw.line(
        [(int(width * 0.07), sole_y), (int(width * 0.94), sole_y)],
        fill="#1a1a1a",
        width=max(3, width // 240),
    )

    toe = [
        (int(width * x), int(height * y))
        for x, y in [
            (0.30, 0.58), (0.34, 0.49), (0.40, 0.45),
            (0.46, 0.44), (0.48, 0.52), (0.44, 0.60), (0.36, 0.62),
        ]
    ]
    draw.line(toe, fill="#333333", width=max(2, width // 320), joint="curve")

    collar = [
        (int(width * x), int(height * y))
        for x, y in [
            (0.62, 0.46), (0.70, 0.42), (0.78, 0.40),
            (0.80, 0.47), (0.72, 0.50), (0.64, 0.52),
        ]
    ]
    draw.line(collar, fill="#333333", width=max(2, width // 320), joint="curve")

    _dashed_line(
        draw,
        (int(width * 0.12), int(height * 0.76)),
        (int(width * 0.92), int(height * 0.77)),
        width=max(2, width // 400),
    )
    _dashed_line(
        draw,
        (int(width * 0.44), int(height * 0.48)),
        (int(width * 0.60), int(height * 0.46)),
        width=max(2, width // 400),
    )

    for i in range(6):
        cx = width * (0.42 + i * 0.035)
        cy = height * (0.52 - i * 0.012)
        r = max(3, width // 110)
        draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            outline="#333333",
            width=max(2, width // 400),
        )


def _dashed_line(draw, p1, p2, fill="#888888", width=2, dash=12, gap=9):
    """在两点之间绘制虚线。"""
    x1, y1 = p1
    x2, y2 = p2
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist == 0:
        return
    dx, dy = (x2 - x1) / dist, (y2 - y1) / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        draw.line(
            [(x1 + dx * pos, y1 + dy * pos), (x1 + dx * end, y1 + dy * end)],
            fill=fill,
            width=width,
        )
        pos = end + gap
