"""工艺 PDF 导出：使用 reportlab 生成中文生产工艺单。

内容来源：工单基本信息 + 关联项目的工艺解析结果（Project.craft_result）
+ 关联 BOM 记录（BomRecord.pieces_json / BomRecord.items）。

项目 / BOM 缺失或其中的 JSON 非法时按空数据处理，保证接口始终能生成 PDF；
中文字体复用 work_order_pdf 的探测与回退逻辑。
"""
import io
import json
from datetime import datetime
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from xml.sax.saxutils import escape

from .work_order_pdf import (
    PRIORITY_LABELS,
    STATUS_LABELS,
    _build_styles,
    _fmt_number,
    _get_cn_font,
    _ref,
)

# 页面左右边距 18mm，A4 正文宽度约 174mm
_PIECES_COL_WIDTHS = [46 * mm, 38 * mm, 34 * mm, 28 * mm, 28 * mm]
_BOM_COL_WIDTHS = [18 * mm, 32 * mm, 56 * mm, 28 * mm, 22 * mm, 18 * mm]

# 部分中文点阵字体（如 SimHei）缺少 ¥ / ² 等字形，PDF 中会显示为空白方框，
# 生成时统一替换为等价且可显示的字符。
_GLYPH_FALLBACKS = str.maketrans({
    "¥": "￥",
    "²": "2",
    "³": "3",
    "\u00a0": " ",
})


def build_work_order_process_pdf(order, project=None, bom_record=None) -> bytes:
    """生成工艺 PDF 字节流。

    order：WorkOrder ORM 对象；project / bom_record：可选的关联 ORM 对象。
    """
    font = _get_cn_font()
    styles = _build_styles(font)
    note_style = ParagraphStyle(
        "process_note",
        fontName=font,
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#888888"),
    )

    craft = _craft_result(project)
    craft_pieces = _craft_pieces(craft)
    bom_pieces = _bom_pieces(bom_record)
    pieces = craft_pieces or bom_pieces

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"生产工艺单 {order.order_no}",
        author="鞋绘智搭",
    )

    story = []

    # 标题
    story.append(Paragraph("鞋绘智搭 · 生产工艺单", styles["title"]))
    story.append(Paragraph(f"PROCESS SHEET / {_esc(order.order_no)}", styles["subtitle"]))
    story.append(Spacer(1, 4 * mm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#333333")))
    story.append(Spacer(1, 3 * mm))

    # 工单基本信息
    story.append(_info_table(order, project, styles))
    story.append(Spacer(1, 2 * mm))

    # 工艺解析
    story.append(Paragraph("工艺解析", styles["section"]))
    if craft:
        story.append(_craft_stats(craft, len(pieces), styles))
        if craft_pieces:
            story.append(Spacer(1, 2 * mm))
            story.append(_pieces_table(craft_pieces, styles))
        elif bom_pieces:
            story.append(
                Paragraph("项目未提供裁片明细，以下裁片面积来自关联 BOM 记录。", note_style)
            )
            story.append(Spacer(1, 2 * mm))
            story.append(_pieces_table(bom_pieces, styles))
        else:
            story.append(Spacer(1, 1 * mm))
            story.append(Paragraph("工艺解析中没有裁片明细。", note_style))

        craft_text = (craft.get("craft_text") or "").strip()
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph("工艺说明", styles["section"]))
        story.append(_multiline(craft_text or "无", styles["normal"]))
    else:
        note = "未获取到项目工艺解析结果"
        if bom_pieces:
            note += "，以下裁片面积来自 BOM 记录"
        story.append(Paragraph(note + "。", note_style))
        if bom_pieces:
            story.append(Spacer(1, 2 * mm))
            story.append(_pieces_table(bom_pieces, styles))

    # 物料清单
    story.append(Paragraph("物料清单", styles["section"]))
    if bom_record is None:
        story.append(Paragraph("未关联 BOM 记录。", note_style))
    else:
        story.extend(_bom_section(bom_record, styles, note_style))

    # 生产说明
    story.append(Paragraph("生产说明", styles["section"]))
    story.append(_multiline(order.remark or "无", styles["normal"]))

    # 签字栏与生成时间：整体保持在同一页，避免签字栏与生成时间被分页拆开
    sign_table = Table(
        [[
            Paragraph("制单人：____________", styles["normal"]),
            Paragraph("审核：____________", styles["normal"]),
            Paragraph("车间签收：____________", styles["normal"]),
        ]],
        colWidths=[58 * mm, 58 * mm, 58 * mm],
    )
    sign_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story.append(KeepTogether([
        Spacer(1, 12 * mm),
        sign_table,
        Spacer(1, 4 * mm),
        Paragraph(f"生成时间：{datetime.now():%Y-%m-%d %H:%M:%S}", styles["small"]),
    ]))

    doc.build(story)
    return buffer.getvalue()


def _info_table(order, project, styles: dict) -> Table:
    """工单基本信息表。"""
    status_label = STATUS_LABELS.get(order.status, order.status or "-")
    priority_label = PRIORITY_LABELS.get(order.priority, order.priority or "-")
    due_date = order.due_date.strftime("%Y-%m-%d") if order.due_date else "-"
    created_at = order.created_at.strftime("%Y-%m-%d %H:%M") if order.created_at else "-"
    status_updated = (
        order.status_updated_at.strftime("%Y-%m-%d %H:%M")
        if order.status_updated_at
        else "-"
    )
    project_ref = _ref(order.project_id)
    if project is not None and project.name:
        project_ref = f"{project_ref} · {project.name}"

    rows = [
        ("工单号", order.order_no, "状态", status_label),
        ("款式名称", order.title, "优先级", priority_label),
        ("生产数量", f"{order.quantity or 0} 双", "车间", order.workshop or "-"),
        ("负责人", order.assignee or "-", "交货日期", due_date),
        ("创建时间", created_at, "状态更新时间", status_updated),
        ("关联项目", project_ref, "关联BOM", _ref(order.bom_id)),
    ]
    data = [
        [
            Paragraph(_esc(label1), styles["cell"]),
            Paragraph(_esc(value1), styles["cell"]),
            Paragraph(_esc(label2), styles["cell"]),
            Paragraph(_esc(value2), styles["cell"]),
        ]
        for label1, value1, label2, value2 in rows
    ]
    table = Table(data, colWidths=[22 * mm, 63 * mm, 26 * mm, 63 * mm])
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f2f2f2")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f2f2f2")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def _craft_stats(craft: Dict[str, Any], piece_total: int, styles: dict) -> Table:
    """工艺摘要：裁片 / 车线 / 冲孔数量。"""
    summary = craft.get("summary") if isinstance(craft.get("summary"), dict) else {}
    piece_count = summary.get("piece_count")
    stitch_count = summary.get("stitch_count")
    hole_count = summary.get("hole_count")
    if piece_count is None:
        piece_count = piece_total

    labels = [
        f"裁片：{_fmt_int(piece_count)} 块",
        f"车线：{_fmt_int(stitch_count)} 条",
        f"冲孔：{_fmt_int(hole_count)} 个",
    ]
    table = Table(
        [[Paragraph(_esc(text), styles["normal"]) for text in labels]],
        colWidths=[58 * mm, 58 * mm, 58 * mm],
    )
    table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#eeeeee")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fafafa")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def _pieces_table(pieces: List[Dict[str, Any]], styles: dict) -> Table:
    """裁片明细表；表头在跨页时重复。"""
    header = ["裁片", "物料", "面积 mm2", "面积 m2", "周长 mm"]
    rows = [[Paragraph(_esc(text), styles["cell_header"]) for text in header]]
    for index, piece in enumerate(pieces, start=1):
        name = _text(piece.get("name")) or f"裁片 {index}"
        rows.append([
            Paragraph(_esc(name), styles["cell"]),
            Paragraph(_esc(piece.get("material") or "面料"), styles["cell"]),
            Paragraph(_esc(_fmt_decimal(piece.get("area_mm2"), 2)), styles["cell"]),
            Paragraph(_esc(_fmt_decimal(piece.get("area_m2"), 4)), styles["cell"]),
            Paragraph(_esc(_fmt_decimal(piece.get("perimeter_mm"), 2)), styles["cell"]),
        ])

    table = Table(rows, colWidths=_PIECES_COL_WIDTHS, repeatRows=1)
    table.setStyle(_table_style())
    return table


def _bom_section(bom_record, styles: dict, note_style) -> List[Any]:
    """物料清单区：明细表 + 面积 / 金额摘要；无明细时给出说明。"""
    items = sorted(bom_record.items, key=lambda row: row.id or 0)
    if not items:
        return [Paragraph("关联 BOM 记录暂无物料明细。", note_style)]

    header = ["类别", "名称", "规格", "用量", "金额", "备注"]
    rows = [[Paragraph(_esc(text), styles["cell_header"]) for text in header]]
    for item in items:
        unit = str(item.unit or "").strip()
        rows.append([
            Paragraph(_esc(item.category), styles["cell"]),
            Paragraph(_esc(item.name), styles["cell"]),
            Paragraph(_esc(item.spec), styles["cell"]),
            Paragraph(_esc(f"{_fmt_number(item.quantity or 0)} {unit}".strip()), styles["cell"]),
            Paragraph(_esc(f"￥{float(item.amount or 0):.2f}"), styles["cell"]),
            Paragraph(_esc(item.remark), styles["cell"]),
        ])

    table = Table(rows, colWidths=_BOM_COL_WIDTHS, repeatRows=1)
    table.setStyle(_table_style())

    summary = (
        f"净面积 {float(bom_record.net_area_m2 or 0):.4f} m2，"
        f"含损耗 {float(bom_record.gross_area_m2 or 0):.4f} m2，"
        f"面料约 {float(bom_record.fabric_length_m or 0):.3f} 米，"
        f"预估金额 ￥{float(bom_record.total_cost or 0):.2f}。"
    )
    return [table, Spacer(1, 2 * mm), Paragraph(_esc(summary), styles["small"])]


def _table_style() -> TableStyle:
    """明细表通用样式：蓝色表头、细灰网格。"""
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E86AB")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ])


def _multiline(text: str, style) -> Paragraph:
    """多行文本转段落：先做字形替换与转义，再保留换行。"""
    return Paragraph(_esc(text).replace("\n", "<br/>"), style)


def _craft_result(project) -> Dict[str, Any]:
    """读取项目工艺解析 JSON；无项目、空值或非法 JSON 时返回空字典。"""
    if project is None:
        return {}
    data = _loads(project.craft_result, {})
    return data if isinstance(data, dict) else {}


def _craft_pieces(craft: Dict[str, Any]) -> List[Dict[str, Any]]:
    """工艺解析中的裁片数组，结构非法时按空处理。"""
    pieces = craft.get("pieces")
    if not isinstance(pieces, list):
        return []
    return [item for item in pieces if isinstance(item, dict)]


def _bom_pieces(bom_record) -> List[Dict[str, Any]]:
    """BOM 记录中的裁片数组，作为工艺解析无裁片时的回退来源。"""
    if bom_record is None:
        return []
    pieces = _loads(bom_record.pieces_json, [])
    if not isinstance(pieces, list):
        return []
    return [item for item in pieces if isinstance(item, dict)]


def _loads(value: Any, default: Any) -> Any:
    """安全解析 JSON 文本；类型不符或解析失败时返回 default。"""
    if value is None or value == "":
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return default
    return parsed if isinstance(parsed, type(default)) else default


def _text(value: Any, default: str = "") -> str:
    """空值统一转为空字符串，便于后续兜底。"""
    if value is None:
        return default
    return str(value).strip()


def _esc(value: Any, default: str = "-") -> str:
    """展示文本：空值兜底、替换字体缺失字形并转义 HTML 特殊字符。"""
    text = _text(value, default) or default
    return escape(text.translate(_GLYPH_FALLBACKS))


def _fmt_int(value: Any) -> str:
    """整数展示：非法值回退为 0。"""
    try:
        return str(int(value))
    except (TypeError, ValueError):
        return "0"


def _fmt_decimal(value: Any, digits: int) -> str:
    """浮点数展示：空值 / 非法值返回破折号。"""
    if value is None or value == "":
        return "-"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "-"
    return f"{number:.{digits}f}"
