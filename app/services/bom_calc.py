"""BOM 物料核算：根据裁片坐标计算面积、叠加损耗，生成面料用量与辅料预估。

核算流程：
    裁片坐标 → 多边形面积/周长 → 毫米面积 → 汇总净面积
    → 乘损耗系数得到含损耗面积 → 按门幅与排料利用率估算面料长度
    → 生成面料清单与辅料预估。

辅料（缝纫线、冲孔配件、粘合胶）为经验估算；
后续可接入真实物料库 / 排料系统替换本模块的估算规则。
"""
import math
from typing import Dict, List, Optional

from shapely.geometry import Polygon as ShapelyPolygon

# 辅料估算常量
SEAM_TO_THREAD_RATIO = 3.0   # 缝线消耗系数：缝线长度 ≈ 缝迹长度 × 3
PERIMETER_SEAM_RATIO = 1.5   # 无车线数据时，按裁片周长放大估算缝迹长度
GLUE_KG_PER_M2 = 0.06        # 粘合胶单耗（kg/m²）


def calculate_bom(
    pieces: List[Dict],
    *,
    coordinate_type: str,
    image_size: Optional[Dict],
    mm_per_pixel: float,
    loss_rate: float,
    fabric_width_mm: float,
    fabric_utilization: float,
    include_accessories: bool,
    stitch_length_mm: Optional[float],
    hole_count: Optional[int],
    prices: Dict[str, float],
) -> Dict:
    """执行 BOM 核算，返回裁片明细、物料清单、汇总面积与说明文字。"""
    if not pieces:
        raise ValueError("裁片列表不能为空")
    if coordinate_type not in ("normalized", "pixel"):
        raise ValueError("coordinate_type 仅支持 normalized 或 pixel")
    if coordinate_type == "normalized":
        if not image_size or not image_size.get("width") or not image_size.get("height"):
            raise ValueError("归一化坐标需要提供 image_size（width / height）")

    scale = float(mm_per_pixel)
    piece_results: List[Dict] = []
    material_net_mm2: Dict[str, float] = {}
    net_area_mm2 = 0.0
    total_perimeter_mm = 0.0

    for index, piece in enumerate(pieces, start=1):
        name = str(piece.get("name") or f"裁片{index}")[:60]
        material = str(piece.get("material") or "面料")[:40]
        points = _normalize_points(piece.get("polygon") or [], coordinate_type, image_size)

        area_px, perimeter_px = _polygon_metrics(points)
        if area_px <= 1e-9:
            raise ValueError(f"裁片「{name}」坐标无效或面积为零")

        area_mm2 = area_px * scale * scale
        perimeter_mm = perimeter_px * scale
        piece_results.append({
            "name": name,
            "material": material,
            "area_mm2": round(area_mm2, 2),
            "area_m2": round(area_mm2 / 1_000_000, 6),
            "perimeter_mm": round(perimeter_mm, 2),
        })

        net_area_mm2 += area_mm2
        total_perimeter_mm += perimeter_mm
        material_net_mm2[material] = material_net_mm2.get(material, 0.0) + area_mm2

    # 面积与面料用料
    net_area_m2 = net_area_mm2 / 1_000_000
    gross_area_m2 = net_area_m2 * (1 + loss_rate)
    width_m = fabric_width_mm / 1000
    effective_width_m = width_m * fabric_utilization
    fabric_length_m = gross_area_m2 / effective_width_m if effective_width_m > 0 else 0.0

    items: List[Dict] = []

    # 面料清单：按物料分组，分别给出含量与长度
    fabric_price = float(prices.get("fabric_price_per_m", 0) or 0)
    for material, group_net_mm2 in material_net_mm2.items():
        group_net_m2 = group_net_mm2 / 1_000_000
        group_gross_m2 = group_net_m2 * (1 + loss_rate)
        group_length_m = group_gross_m2 / effective_width_m if effective_width_m > 0 else 0.0
        quantity = round(group_length_m, 3)
        piece_names = "、".join(
            p["name"] for p in piece_results if p["material"] == material
        )
        items.append({
            "category": "面料",
            "name": material,
            "spec": f"门幅{fabric_width_mm:.0f}mm，利用率{fabric_utilization * 100:.0f}%",
            "quantity": quantity,
            "unit": "米",
            "unit_price": round(fabric_price, 2),
            "amount": round(quantity * fabric_price, 2),
            "remark": (
                f"净面积 {group_net_m2:.4f} m²，含损耗 {group_gross_m2:.4f} m²；"
                f"裁片：{piece_names}"
            ),
        })

    # 辅料预估：缝纫线、冲孔配件、粘合胶
    if include_accessories:
        items.extend(
            _accessory_items(
                total_perimeter_mm=total_perimeter_mm,
                gross_area_m2=gross_area_m2,
                stitch_length_mm=stitch_length_mm,
                hole_count=hole_count,
                prices=prices,
            )
        )

    total_cost = round(sum(item["amount"] for item in items), 2)
    summary_text = _build_summary(
        piece_count=len(piece_results),
        net_area_m2=net_area_m2,
        gross_area_m2=gross_area_m2,
        loss_rate=loss_rate,
        fabric_width_mm=fabric_width_mm,
        fabric_utilization=fabric_utilization,
        fabric_length_m=fabric_length_m,
        items=items,
        total_cost=total_cost,
    )

    return {
        "piece_count": len(piece_results),
        "net_area_m2": round(net_area_m2, 6),
        "gross_area_m2": round(gross_area_m2, 6),
        "fabric_length_m": round(fabric_length_m, 3),
        "total_cost": total_cost,
        "pieces": piece_results,
        "items": items,
        "summary_text": summary_text,
    }


def _normalize_points(raw_points, coordinate_type: str, image_size: Optional[Dict]):
    """把多边形统一转换为像素坐标，并做基础合法性校验。"""
    if len(raw_points) < 3:
        raise ValueError("裁片多边形至少需要 3 个顶点")

    width = float(image_size["width"]) if image_size else 0.0
    height = float(image_size["height"]) if image_size else 0.0

    points = []
    for point in raw_points:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            raise ValueError("裁片坐标格式错误，应为 [[x, y], ...]")
        x, y = float(point[0]), float(point[1])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("裁片坐标包含非法数值")

        if coordinate_type == "normalized":
            if not (0 <= x <= 1 and 0 <= y <= 1):
                raise ValueError("归一化坐标需在 0~1 之间")
            x *= width
            y *= height

        points.append((x, y))
    return points


def _polygon_metrics(points) -> tuple:
    """计算多边形面积与周长（像素单位），自动修复自相交。"""
    try:
        poly = ShapelyPolygon(points)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty:
            return 0.0, 0.0

        if poly.geom_type == "MultiPolygon":
            return float(sum(g.area for g in poly.geoms)), float(sum(g.length for g in poly.geoms))
        if poly.geom_type != "Polygon":
            return 0.0, 0.0
        return float(poly.area), float(poly.length)
    except Exception:
        return 0.0, 0.0


def _accessory_items(
    *,
    total_perimeter_mm: float,
    gross_area_m2: float,
    stitch_length_mm: Optional[float],
    hole_count: Optional[int],
    prices: Dict[str, float],
) -> List[Dict]:
    """生成辅料预估行。"""
    items: List[Dict] = []

    # 缝纫线：优先使用输入车线长度，否则按裁片周长放大估算
    if stitch_length_mm and stitch_length_mm > 0:
        seam_mm = float(stitch_length_mm)
        seam_note = "按输入车线长度估算"
    else:
        seam_mm = total_perimeter_mm * PERIMETER_SEAM_RATIO
        seam_note = "按裁片周长×1.5估算缝迹长度"

    thread_m = seam_mm * SEAM_TO_THREAD_RATIO / 1000
    if thread_m > 0:
        quantity = round(thread_m, 2)
        price = float(prices.get("thread_price_per_m", 0) or 0)
        items.append({
            "category": "辅料",
            "name": "缝纫线",
            "spec": "涤纶缝纫线",
            "quantity": quantity,
            "unit": "米",
            "unit_price": round(price, 2),
            "amount": round(quantity * price, 2),
            "remark": f"{seam_note}，缝线消耗系数 {SEAM_TO_THREAD_RATIO}×",
        })

    # 冲孔配件
    if hole_count and hole_count > 0:
        quantity = int(hole_count)
        price = float(prices.get("hole_price_per_piece", 0) or 0)
        items.append({
            "category": "辅料",
            "name": "鞋眼/冲孔配件",
            "spec": "金属鞋眼",
            "quantity": quantity,
            "unit": "个",
            "unit_price": round(price, 2),
            "amount": round(quantity * price, 2),
            "remark": "按冲孔数量预估",
        })

    # 粘合胶
    glue_kg = gross_area_m2 * GLUE_KG_PER_M2
    if glue_kg > 0:
        quantity = round(glue_kg, 3)
        price = float(prices.get("glue_price_per_kg", 0) or 0)
        items.append({
            "category": "辅料",
            "name": "粘合胶",
            "spec": "水性鞋用胶",
            "quantity": quantity,
            "unit": "kg",
            "unit_price": round(price, 2),
            "amount": round(quantity * price, 2),
            "remark": f"按含损耗面积×{GLUE_KG_PER_M2}kg/m²估算",
        })

    return items


def _build_summary(
    *,
    piece_count: int,
    net_area_m2: float,
    gross_area_m2: float,
    loss_rate: float,
    fabric_width_mm: float,
    fabric_utilization: float,
    fabric_length_m: float,
    items: List[Dict],
    total_cost: float,
) -> str:
    """生成中文 BOM 核算说明。"""
    lines = [
        f"【BOM 核算】共 {piece_count} 块裁片，净面积 {net_area_m2:.4f} m²；"
        f"损耗系数 {loss_rate * 100:.1f}%，含损耗面积 {gross_area_m2:.4f} m²。",
        f"【面料用量】按门幅 {fabric_width_mm:.0f}mm、排料利用率 "
        f"{fabric_utilization * 100:.0f}% 估算，总用料约 {fabric_length_m:.3f} 米。",
    ]
    accessories = [
        f"{item['name']} {item['quantity']}{item['unit']}"
        for item in items
        if item["category"] == "辅料"
    ]
    lines.append(
        f"【辅料预估】{'、'.join(accessories) if accessories else '无'}（经验估算，仅供参考）。"
    )
    lines.append(f"【金额】预估合计 ¥{total_cost:.2f}。")
    return "\n".join(lines)
