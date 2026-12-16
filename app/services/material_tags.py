"""素材标签自动生成。

当前基于图像基础特征（主色、背景、纹理密度、宽高比例）给出中文标签，
属于基础模拟逻辑；后续可替换为训练好的图片分类 / 多标签模型。

TODO(模型接入)：把 generate_tags 内部的特征规则替换为模型推理即可，
返回 List[str] 的约定保持不变。
"""
from typing import List

import cv2
import numpy as np
from PIL import Image

# 色相区间到中文颜色的映射（OpenCV 色相范围 0~180）
_COLOR_STOPS = [
    (0, 10, "红色"),
    (10, 22, "橙色"),
    (22, 35, "黄色"),
    (35, 78, "绿色"),
    (78, 95, "青色"),
    (95, 130, "蓝色"),
    (130, 155, "紫色"),
    (155, 170, "粉色"),
    (170, 180, "红色"),
]


def normalize_tags(tags: List[str], limit: int = 20, max_len: int = 30) -> List[str]:
    """清洗标签：去空白、去重、限长限量。"""
    result: List[str] = []
    for raw in tags or []:
        tag = (raw or "").strip()
        if not tag:
            continue
        tag = tag[:max_len]
        if tag not in result:
            result.append(tag)
        if len(result) >= limit:
            break
    return result


def generate_tags(image: Image.Image, filename: str = "") -> List[str]:
    """根据图片内容自动生成中文标签。"""
    rgb = image.convert("RGB")
    # 缩小到 512 以内以加快分析，不影响特征判断
    work = rgb.copy()
    work.thumbnail((512, 512))
    arr = np.array(work)
    height, width = arr.shape[:2]
    if height == 0 or width == 0:
        return ["鞋样"]

    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)

    tags: List[str] = ["鞋样"]
    tags.extend(_color_tags(hsv))
    tags.append(_background_tag(arr))
    tags.append(_texture_tag(gray))
    tags.append(_shape_tag(rgb.width, rgb.height))
    if min(rgb.size) >= 1000:
        tags.append("高清图")

    return normalize_tags(tags, limit=8)


def _hue_name(hue: float) -> str:
    """根据色相值返回中文颜色名。"""
    for low, high, name in _COLOR_STOPS:
        if low <= hue < high:
            return name
    return "彩色"


def _color_tags(hsv: np.ndarray) -> List[str]:
    """提取主色标签：少量彩色取色相，灰白黑按明度归类。"""
    hue, saturation, value = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    total = hue.size
    if total == 0:
        return []

    chromatic = (saturation > 60) & (value > 50)
    achromatic = saturation <= 60
    chroma_ratio = float(chromatic.sum()) / total
    achroma_ratio = float(achromatic.sum()) / total

    color_tags: List[str] = []

    # 彩色主色：统计色相直方图，取占比最高的 1~2 个色相
    if chroma_ratio >= 0.10:
        hues = hue[chromatic]
        hist, edges = np.histogram(hues, bins=18, range=(0, 180))
        for index in np.argsort(hist)[::-1][:2]:
            if hist[index] <= 0:
                continue
            if hist[index] / max(1, hues.size) < 0.08:
                continue
            center = float((edges[index] + edges[index + 1]) / 2)
            color_tags.append(_hue_name(center))

    # 灰白黑主色：按无彩色像素平均明度归类
    gray_tag = None
    if achroma_ratio >= 0.20:
        values = value[achromatic]
        mean_value = float(values.mean()) if values.size else 0.0
        if mean_value >= 205:
            gray_tag = "白色系"
        elif mean_value >= 120:
            gray_tag = "灰色系"
        else:
            gray_tag = "黑色系"

    # 无彩色占比很高时优先展示，其他情况彩色优先
    if achroma_ratio >= 0.5:
        candidates = ([gray_tag] if gray_tag else []) + color_tags
    else:
        candidates = color_tags + ([gray_tag] if gray_tag else [])

    result: List[str] = []
    for tag in candidates:
        if tag and tag not in result:
            result.append(tag)
    return result[:2]


def _background_tag(arr: np.ndarray) -> str:
    """根据四周边框像素亮度判断背景类型。"""
    height, width = arr.shape[:2]
    edge = max(1, min(height, width) // 20)
    border = np.concatenate([
        arr[:edge].reshape(-1, 3),
        arr[-edge:].reshape(-1, 3),
        arr[:, :edge].reshape(-1, 3),
        arr[:, -edge:].reshape(-1, 3),
    ])
    brightness = float(border.mean())
    if brightness >= 210:
        return "白底图"
    if brightness <= 60:
        return "深色底"
    return "实景背景"


def _texture_tag(gray: np.ndarray) -> str:
    """根据边缘像素占比判断纹理复杂度。"""
    edges = cv2.Canny(gray, 60, 160)
    density = float((edges > 0).sum()) / edges.size
    if density >= 0.12:
        return "纹理丰富"
    if density <= 0.03:
        return "线条简洁"
    return "细节适中"


def _shape_tag(width: int, height: int) -> str:
    """根据宽高比判断横竖构图。"""
    if height <= 0:
        return "方图"
    ratio = width / height
    if ratio >= 1.15:
        return "横图"
    if ratio <= 0.87:
        return "竖图"
    return "方图"
