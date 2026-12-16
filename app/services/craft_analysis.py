"""工艺解析：识别裁片、车线、冲孔，并生成标注图与工艺文字。

当前为基础图像处理模拟逻辑（OpenCV + Shapely），预留模型接入点：
后续可用训练好的分割 / 检测模型替换 _detect_pieces、_detect_stitch_lines、
_detect_holes 三个函数，只要保持返回的数据结构不变即可无缝切换。
"""
import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon as ShapelyPolygon

from ..config import MAX_IMAGE_SIDE, MM_PER_PIXEL
from ..utils.images import hex_to_rgb, limit_image_size, load_font

# 标注配色
_PIECE_COLORS = ["#E4572E", "#17BEBB", "#2E86AB", "#F18F01", "#6A4C93", "#3A7D44"]
_STITCH_COLOR = "#12B886"
_HOLE_COLOR = "#1C7ED6"

# 识别参数
_MIN_AREA_RATIO = 0.004   # 裁片最小面积占比，过滤噪点
_MAX_PIECE = 8            # 最多输出的裁片数
_MAX_STITCH = 40          # 最多输出的车线段数
_MAX_HOLE = 60            # 最多输出的冲孔数
_SIMPLIFY_TOLERANCE = 1.5 # 多边形简化容差（像素）


def analyze_upper(image: Image.Image) -> Tuple[Image.Image, Dict]:
    """对鞋面图片做工艺解析，返回 (标注图, 结果字典)。"""
    rgb = limit_image_size(image.convert("RGB"), MAX_IMAGE_SIDE)
    bgr = cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)
    height, width = bgr.shape[:2]

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray_blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(gray_blur, 50, 150)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

    pieces = _detect_pieces(gray, edges, width, height)
    stitches = _detect_stitch_lines(edges, width, height)
    holes = _detect_holes(gray_blur, width, height)

    # 过滤落在裁片区域之外的噪声（如说明文字导致的误检）
    stitches, holes = _filter_by_roi(pieces, stitches, holes, width, height)

    annotated = _draw_annotations(rgb, pieces, stitches, holes, width, height)
    craft_text = _build_craft_text(pieces, stitches, holes, width, height)

    result = {
        "image_size": {"width": width, "height": height},
        "craft_text": craft_text,
        "pieces": pieces,
        "stitch_lines": stitches,
        "holes": holes,
        "summary": {
            "piece_count": len(pieces),
            "stitch_count": len(stitches),
            "hole_count": len(holes),
        },
    }
    return annotated, result


# ---------------- 噪声过滤 ----------------
def _filter_by_roi(
    pieces: List[Dict],
    stitches: List[Dict],
    holes: List[Dict],
    width: int,
    height: int,
) -> Tuple[List[Dict], List[Dict]]:
    """只保留落在裁片区域内（并略微外扩）的车线中点与冲孔圆心。"""
    if not pieces:
        return stitches, holes

    mask = np.zeros((height, width), np.uint8)
    for piece in pieces:
        pts = np.array(piece["pixel_polygon"], dtype=np.int32)
        if len(pts) >= 3:
            cv2.fillPoly(mask, [pts], 255)
    # 适当外扩，避免边缘车线/冲孔被误删
    mask = cv2.dilate(mask, np.ones((15, 15), np.uint8), iterations=1)

    kept_stitches: List[Dict] = []
    for line in stitches:
        (x1, y1), (x2, y2) = line["pixel_points"]
        mx, my = int((x1 + x2) / 2), int((y1 + y2) / 2)
        if 0 <= mx < width and 0 <= my < height and mask[my, mx] > 0:
            kept_stitches.append(line)

    kept_holes: List[Dict] = []
    for hole in holes:
        x, y = hole["pixel_center"]
        if 0 <= x < width and 0 <= y < height and mask[y, x] > 0:
            kept_holes.append(hole)

    # 过滤后重新编号
    for index, line in enumerate(kept_stitches, start=1):
        line["id"] = index
    for index, hole in enumerate(kept_holes, start=1):
        hole["id"] = index
    return kept_stitches, kept_holes


# ---------------- 裁片识别 ----------------
def _detect_pieces(gray: np.ndarray, edges: np.ndarray, width: int, height: int) -> List[Dict]:
    """识别裁片：优先取闭合区域，不足时用描边轮廓兜底。"""
    min_area = width * height * _MIN_AREA_RATIO

    # 方案一：基于描边闭合区域（适合线稿）
    _, line_mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    kernel = np.ones((3, 3), np.uint8)
    line_mask = cv2.morphologyEx(line_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    region = cv2.bitwise_not(line_mask)
    contours, _ = cv2.findContours(region, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    pieces = _contours_to_pieces(contours, width, height, min_area)

    # 方案二：描边轮廓兜底（适合实拍图）
    if len(pieces) < 2:
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        pieces = _contours_to_pieces(contours, width, height, min_area)

    # 按面积从大到小排序并限制数量
    pieces.sort(key=lambda p: p["area"], reverse=True)
    pieces = pieces[:_MAX_PIECE]
    _name_pieces(pieces, width)
    return pieces


def _contours_to_pieces(
    contours, width: int, height: int, min_area: float
) -> List[Dict]:
    """把 OpenCV 轮廓批量转换为裁片字典。"""
    total = width * height
    pieces: List[Dict] = []

    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area:
            continue

        # 过滤整图背景：包围盒同时贴近三条以上边界
        x, y, bw, bh = cv2.boundingRect(contour)
        border_hits = sum([
            x <= 2,
            y <= 2,
            x + bw >= width - 2,
            y + bh >= height - 2,
        ])
        if border_hits >= 3:
            continue

        # 过滤文字下划线等细长条带，避免被误判为裁片
        if bw > 6 * bh or bh > 6 * bw:
            continue

        perimeter = cv2.arcLength(contour, True)
        if perimeter <= 0:
            continue
        approx = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
        points = approx.reshape(-1, 2)
        if len(points) < 3:
            continue

        cleaned = _clean_polygon(points.tolist(), min_area)
        if cleaned is None:
            continue
        shapely_poly, coords = cleaned

        xs = [p[0] for p in coords]
        ys = [p[1] for p in coords]
        centroid = shapely_poly.centroid

        pieces.append({
            "id": len(pieces) + 1,
            "name": "",
            "color": _PIECE_COLORS[len(pieces) % len(_PIECE_COLORS)],
            "polygon": [[round(px / width, 4), round(py / height, 4)] for px, py in coords],
            "pixel_polygon": [[int(px), int(py)] for px, py in coords],
            "area": round(float(shapely_poly.area), 1),
            "bbox": [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))],
            "centroid": [round(centroid.x / width, 4), round(centroid.y / height, 4)],
        })

    return pieces


def _clean_polygon(points, min_area: float) -> Optional[Tuple[ShapelyPolygon, List[Tuple[float, float]]]]:
    """用 Shapely 修复并简化多边形，返回 (多边形, 顶点列表)。"""
    try:
        poly = ShapelyPolygon(points)
        if not poly.is_valid:
            # buffer(0) 可修复自相交等问题
            poly = poly.buffer(0)
        if poly.is_empty:
            return None
        if poly.geom_type == "MultiPolygon":
            poly = max(poly.geoms, key=lambda g: g.area)
        if poly.geom_type != "Polygon" or poly.area < min_area:
            return None

        poly = poly.simplify(_SIMPLIFY_TOLERANCE, preserve_topology=True)
        if poly.is_empty or poly.geom_type != "Polygon" or poly.area < min_area:
            return None

        coords = [(float(px), float(py)) for px, py in list(poly.exterior.coords)[:-1]]
        if len(coords) < 3:
            return None
        return poly, coords
    except Exception:
        return None


def _name_pieces(pieces: List[Dict], width: int) -> None:
    """按位置命名裁片、重新编号并分配颜色。"""
    if not pieces:
        return

    for index, piece in enumerate(pieces):
        x0, _, x1, _ = piece["bbox"]
        # 面积最大且横向覆盖很宽时，视为整鞋外轮廓
        if index == 0 and (x1 - x0) > width * 0.7:
            piece["name"] = "整鞋外轮廓"
            continue

        cx = piece["centroid"][0]
        if cx < 0.32:
            piece["name"] = "鞋头裁片"
        elif cx < 0.40:
            piece["name"] = "前帮裁片"
        elif cx < 0.62:
            piece["name"] = "腰帮裁片"
        elif cx < 0.72:
            piece["name"] = "后帮裁片"
        else:
            piece["name"] = "后跟裁片"

    # 重新编号、配色，并处理重名
    counter: Dict[str, int] = {}
    for index, piece in enumerate(pieces):
        base_name = piece["name"]
        counter[base_name] = counter.get(base_name, 0) + 1
        piece["id"] = index + 1
        piece["color"] = _PIECE_COLORS[index % len(_PIECE_COLORS)]
        if counter[base_name] > 1:
            piece["name"] = f"{base_name}{counter[base_name]}"


# ---------------- 车线识别 ----------------
def _detect_stitch_lines(edges: np.ndarray, width: int, height: int) -> List[Dict]:
    """用概率霍夫变换提取直线车线段。"""
    min_length = max(12, int(width * 0.04))
    raw = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi / 180,
        threshold=35,
        minLineLength=min_length,
        maxLineGap=8,
    )
    lines: List[Dict] = []
    if raw is None:
        return lines

    # 不同 OpenCV 版本返回形状可能是 (N,1,4) 或 (N,4)，统一成 (N,4)
    for segment in raw.reshape(-1, 4)[: _MAX_STITCH * 2]:
        x1, y1, x2, y2 = [int(v) for v in segment]
        length = math.hypot(x2 - x1, y2 - y1)
        if length < min_length:
            continue
        lines.append({
            "id": len(lines) + 1,
            "points": [
                [round(x1 / width, 4), round(y1 / height, 4)],
                [round(x2 / width, 4), round(y2 / height, 4)],
            ],
            "pixel_points": [[x1, y1], [x2, y2]],
            "length_px": round(length, 1),
        })
        if len(lines) >= _MAX_STITCH:
            break
    return lines


# ---------------- 冲孔识别 ----------------
def _detect_holes(gray_blur: np.ndarray, width: int, height: int) -> List[Dict]:
    """用霍夫圆检测提取冲孔。"""
    raw = cv2.HoughCircles(
        gray_blur,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=max(10, int(width * 0.025)),
        param1=120,
        param2=24,
        minRadius=max(2, int(width * 0.004)),
        maxRadius=max(5, int(width * 0.035)),
    )
    holes: List[Dict] = []
    if raw is None:
        return holes

    # 不同 OpenCV 版本返回形状可能是 (1,M,3) 或 (M,3)，统一成 (M,3)
    circles = np.round(raw.reshape(-1, 3)).astype(int)
    for cx, cy, radius in circles[:_MAX_HOLE]:
        holes.append({
            "id": len(holes) + 1,
            "center": [round(int(cx) / width, 4), round(int(cy) / height, 4)],
            "radius": round(int(radius) / max(width, height), 4),
            "pixel_center": [int(cx), int(cy)],
            "pixel_radius": int(radius),
        })
    return holes


# ---------------- 标注图绘制 ----------------
def _draw_annotations(
    rgb: Image.Image,
    pieces: List[Dict],
    stitches: List[Dict],
    holes: List[Dict],
    width: int,
    height: int,
) -> Image.Image:
    """在图片上绘制裁片多边形、车线、冲孔及图例。"""
    base = rgb.copy()
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)

    # 先画半透明裁片填充，避免遮挡线条
    for piece in pieces:
        color = hex_to_rgb(piece["color"])
        pts = [tuple(p) for p in piece["pixel_polygon"]]
        overlay_draw.polygon(pts, fill=color + (40,), outline=color + (255,))

    base = Image.alpha_composite(base.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(base)
    line_width = max(2, width // 400)
    font = load_font(max(14, width // 55))

    # 裁片轮廓与名称
    for index, piece in enumerate(pieces):
        color = hex_to_rgb(piece["color"])
        pts = [tuple(p) for p in piece["pixel_polygon"]]
        draw.line(pts + [pts[0]], fill=color, width=line_width + 1, joint="curve")

        cx = int(piece["centroid"][0] * width)
        # 垂直错位，避免嵌套裁片的标签重叠
        cy = int(piece["centroid"][1] * height) + index * 18
        label = piece["name"]
        text_bbox = draw.textbbox((0, 0), label, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]
        draw.text(
            (cx - text_w / 2, cy - text_h / 2),
            label,
            fill=color,
            font=font,
            stroke_width=2,
            stroke_fill="white",
        )

    # 车线
    stitch_color = hex_to_rgb(_STITCH_COLOR)
    for line in stitches:
        p1, p2 = line["pixel_points"]
        draw.line([tuple(p1), tuple(p2)], fill=stitch_color, width=line_width)

    # 冲孔
    hole_color = hex_to_rgb(_HOLE_COLOR)
    for hole in holes:
        x, y = hole["pixel_center"]
        r = hole["pixel_radius"]
        draw.ellipse([x - r, y - r, x + r, y + r], outline=hole_color, width=line_width)

    # 左上角图例（加白色底板保证可读性）
    legend_font = load_font(max(13, width // 60))
    legend = [
        (f"裁片 {len(pieces)}", _PIECE_COLORS[0]),
        (f"车线 {len(stitches)}", _STITCH_COLOR),
        (f"冲孔 {len(holes)}", _HOLE_COLOR),
    ]
    panel_width = 190
    panel_height = len(legend) * 26 + 10
    draw.rectangle([8, 8, 8 + panel_width, 8 + panel_height], fill="white", outline="#cccccc")
    legend_y = 12
    for text, color in legend:
        c = hex_to_rgb(color)
        draw.rectangle([12, legend_y + 3, 30, legend_y + 17], fill=c)
        draw.text(
            (40, legend_y),
            text,
            fill="#222222",
            font=legend_font,
            stroke_width=2,
            stroke_fill="white",
        )
        legend_y += 26

    return base.convert("RGB")


# ---------------- 工艺文字生成 ----------------
def _build_craft_text(
    pieces: List[Dict],
    stitches: List[Dict],
    holes: List[Dict],
    width: int,
    height: int,
) -> str:
    """根据识别结果生成中文工艺说明文字。"""
    lines = [f"【图像】尺寸 {width}×{height}px，按 1px≈{MM_PER_PIXEL}mm 粗略换算。"]

    lines.append(f"【裁片】共识别到 {len(pieces)} 块：")
    for piece in pieces:
        area_mm2 = piece["area"] * (MM_PER_PIXEL ** 2)
        vertex_count = len(piece["polygon"])
        lines.append(
            f"  {piece['id']}. {piece['name']}：面积约 {area_mm2:.0f} mm²，轮廓顶点 {vertex_count} 个。"
        )
    if not pieces:
        lines.append("  未识别到有效裁片，请检查图片清晰度或背景对比度。")

    total_length = sum(s["length_px"] for s in stitches)
    lines.append(f"【车线】共 {len(stitches)} 段，总长约 {total_length * MM_PER_PIXEL:.0f} mm。")
    if stitches:
        lines.append("  建议工艺：平车走线，边缘位置可加双针加固；车距建议 2.5~3.0mm。")
    else:
        lines.append("  未检测到明显车线，可人工补充走线路径。")

    if holes:
        avg_diameter = (
            sum(h["pixel_radius"] for h in holes) / len(holes) * 2 * MM_PER_PIXEL
        )
        lines.append(f"【冲孔】共 {len(holes)} 个，平均孔径约 {avg_diameter:.1f} mm（模拟估算）。")
        lines.append("  建议工艺：冲孔机批量冲孔，孔位沿车线均匀分布。")
    else:
        lines.append("【冲孔】未检测到冲孔。")

    lines.append(
        "【说明】以上为模拟识别结果，几何顶点可用于前端 2D 画布定位与后续开版；"
        "后续接入训练模型后提升精度。"
    )
    return "\n".join(lines)
