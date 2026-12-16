"""线稿后处理：把真实模型输出净化成可继续解析 / 矢量化的纯黑白线稿。

真实生图模型常见问题：米白底色、抗锯齿灰边、零星噪点、线条偏浅。
这里做亮度拉伸 + 固定阈值二值化 + 小连通域去噪，保证下游 Canny / BOM 稳定。
"""
import cv2
import numpy as np
from PIL import Image

# 小于该面积的黑色连通域视为噪点（像素）
_MIN_SPECK_AREA = 5


def clean_line_art(image: Image.Image) -> Image.Image:
    """返回白底纯黑线稿；输入尺寸不变。"""
    rgb = image.convert("RGB")
    gray = cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2GRAY)

    # 深色底（模型偶尔出反相图）先反转成正向
    if float(gray.mean()) < 110:
        gray = 255 - gray

    # 亮度拉伸：把背景推到接近纯白，线条压到接近纯黑
    low = float(np.percentile(gray, 2))
    high = float(np.percentile(gray, 98))
    if high - low < 8:
        # 几乎纯色，直接返回，避免把空白图拉成噪点
        return rgb

    stretched = np.clip((gray.astype(np.float32) - low) * 255.0 / (high - low), 0, 255)
    stretched = stretched.astype(np.uint8)

    # 固定阈值：200 以上归白，其余归黑，去掉抗锯齿灰边
    _, binary = cv2.threshold(stretched, 200, 255, cv2.THRESH_BINARY)

    # 去掉极小黑点（文字残留、模型噪点）
    inverse = 255 - binary
    count, labels, stats, _ = cv2.connectedComponentsWithStats(inverse, 8)
    for index in range(1, count):
        if stats[index, cv2.CC_STAT_AREA] < _MIN_SPECK_AREA:
            binary[labels == index] = 255

    return Image.fromarray(cv2.cvtColor(binary, cv2.COLOR_GRAY2RGB))
