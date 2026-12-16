"""工单 PDF 导出：使用 reportlab 生成中文生产工单。

PDF 内容包含工单基本信息、生产备注；若工单关联了 BOM 记录，则附带物料清单。
中文字体优先使用本机字体，找不到时退回 reportlab 内置 CID 字体。
"""
import io
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# 状态 / 优先级中文映射
STATUS_LABELS = {
    "pending": "待生产",
    "in_progress": "生产中",
    "completed": "已完成",
    "cancelled": "已取消",
}
PRIORITY_LABELS = {
    "normal": "普通",
    "urgent": "加急",
    "critical": "特急",
}

# 常见中文字体路径，按顺序尝试
_FONT_CANDIDATES = [
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simsun.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

_cn_font_name = None


def _get_cn_font() -> str:
    """注册并返回可用的中文字体名（进程内只注册一次）。"""
    global _cn_font_name
    if _cn_font_name:
        return _cn_font_name

    for path in _FONT_CANDIDATES:
        if not Path(path).exists():
            continue
        try:
            if path.lower().endswith(".ttc"):
                pdfmetrics.registerFont(TTFont("ShoeCN", path, subfontIndex=0))
            else:
                pdfmetrics.registerFont(TTFont("ShoeCN", path))
            _cn_font_name = "ShoeCN"
            return _cn_font_name
        except Exception:
            # 个别 TTC 字体可能无法被 reportlab 解析，继续尝试下一个
            continue

    # 兜底：reportlab 内置中文 CID 字体
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        _cn_font_name = "STSong-Light"
    except Exception:
        _cn_font_name = "Helvetica"
    return _cn_font_name


def _build_styles(font: str) -> dict:
    """构建 PDF 段落样式。"""
    return {
        "title": ParagraphStyle(
            "title", fontName=font, fontSize=20, leading=26,
            alignment=TA_CENTER, spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", fontName=font, fontSize=9, leading=12,
            alignment=TA_CENTER, textColor=colors.HexColor("#666666"),
        ),
        "section": ParagraphStyle(
            "section", fontName=font, fontSize=12, leading=16,
            spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#1a1a1a"),
        ),
        "normal": ParagraphStyle("normal", fontName=font, fontSize=10, leading=15),
        "cell": ParagraphStyle("cell", fontName=font, fontSize=9.5, leading=13),
        "cell_header": ParagraphStyle(
            "cell_header", fontName=font, fontSize=9.5, leading=13,
            textColor=colors.white,
        ),
        "small": ParagraphStyle(
            "small", fontName=font, fontSize=8, leading=11,
            textColor=colors.HexColor("#888888"),
        ),
    }


def build_work_order_pdf(order, bom_record=None) -> bytes:
    """生成工单 PDF 字节流。

    order：WorkOrder ORM 对象；bom_record：可选 BomRecord ORM 对象。
    """
    font = _get_cn_font()
    styles = _build_styles(font)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"生产工单 {order.order_no}",
        author="鞋绘智搭",
    )

    story = []

    # 标题
    story.append(Paragraph("鞋绘智搭 · 生产工单", styles["title"]))
    story.append(Paragraph("SHOE DESIGN · WORK ORDER", styles["subtitle"]))
    story.append(Spacer(1, 4 * mm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#333333")))
    story.append(Spacer(1, 3 * mm))

    # 基本信息表
    status_label = STATUS_LABELS.get(order.status, order.status or "-")
    priority_label = PRIORITY_LABELS.get(order.priority, order.priority or "-")
    due_date = order.due_date.strftime("%Y-%m-%d") if order.due_date else "-"
    created_at = order.created_at.strftime("%Y-%m-%d %H:%M") if order.created_at else "-"
    status_updated = (
        order.status_updated_at.strftime("%Y-%m-%d %H:%M")
        if order.status_updated_at
        else "-"
    )

    info_rows = [
        ("工单号", order.order_no, "状态", status_label),
        ("款式名称", order.title, "优先级", priority_label),
        ("生产数量", f"{order.quantity} 双", "车间", order.workshop or "-"),
        ("负责人", order.assignee or "-", "交货日期", due_date),
        ("创建时间", created_at, "状态更新时间", status_updated),
        ("关联项目", _ref(order.project_id), "关联BOM", _ref(order.bom_id)),
    ]
    info_data = [
        [
            Paragraph(escape(label1), styles["cell"]),
            Paragraph(escape(str(value1)), styles["cell"]),
            Paragraph(escape(label2), styles["cell"]),
            Paragraph(escape(str(value2)), styles["cell"]),
        ]
        for label1, value1, label2, value2 in info_rows
    ]
    info_table = Table(info_data, colWidths=[22 * mm, 63 * mm, 26 * mm, 57 * mm])
    info_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f2f2f2")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f2f2f2")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(info_table)

    # 生产说明 / 备注
    story.append(Paragraph("生产说明 / 备注", styles["section"]))
    story.append(
        Paragraph(escape(order.remark) if order.remark else "无", styles["normal"])
    )

    # 关联 BOM 物料清单
    if bom_record is not None:
        story.append(Paragraph("物料清单（BOM）", styles["section"]))
        header = ["类别", "名称", "规格", "用量", "单位"]
        bom_rows = [[Paragraph(escape(text), styles["cell_header"]) for text in header]]
        for item in sorted(bom_record.items, key=lambda row: row.id):
            bom_rows.append([
                Paragraph(escape(item.category or ""), styles["cell"]),
                Paragraph(escape(item.name or ""), styles["cell"]),
                Paragraph(escape(item.spec or ""), styles["cell"]),
                Paragraph(escape(_fmt_number(item.quantity)), styles["cell"]),
                Paragraph(escape(item.unit or ""), styles["cell"]),
            ])

        bom_table = Table(
            bom_rows,
            colWidths=[20 * mm, 36 * mm, 62 * mm, 30 * mm, 20 * mm],
            repeatRows=1,
        )
        bom_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E86AB")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(bom_table)

        bom_summary = (
            f"净面积 {bom_record.net_area_m2:.4f} m²，含损耗 {bom_record.gross_area_m2:.4f} m²，"
            f"面料约 {bom_record.fabric_length_m:.3f} 米，预估金额 ¥{bom_record.total_cost:.2f}。"
        )
        story.append(Spacer(1, 2 * mm))
        story.append(Paragraph(escape(bom_summary), styles["small"]))

    # 签字栏与生成时间
    story.append(Spacer(1, 14 * mm))
    sign_table = Table(
        [[
            Paragraph("制单人：____________", styles["normal"]),
            Paragraph("审核：____________", styles["normal"]),
            Paragraph("车间签收：____________", styles["normal"]),
        ]],
        colWidths=[58 * mm, 58 * mm, 58 * mm],
    )
    sign_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story.append(sign_table)
    story.append(Spacer(1, 4 * mm))
    story.append(
        Paragraph(
            f"生成时间：{datetime.now():%Y-%m-%d %H:%M:%S}",
            styles["small"],
        )
    )

    doc.build(story)
    return buffer.getvalue()


def _ref(value) -> str:
    """关联 ID 展示：空值显示为 -。"""
    return str(value) if value is not None else "-"


def _fmt_number(value) -> str:
    """数量格式化：整数不带小数点，小数最多保留 3 位。"""
    number = float(value or 0)
    if number == int(number):
        return str(int(number))
    return f"{number:.3f}".rstrip("0").rstrip(".")
