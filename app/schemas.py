"""请求与响应数据模型（Pydantic v2）。"""
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------- 鞋面生成 ----------------
class TextGenerateRequest(BaseModel):
    """文生鞋面请求。"""

    prompt: str = Field(..., min_length=2, max_length=500, description="鞋面文字描述")
    style: str = Field("", max_length=100, description="风格补充，如『运动跑鞋』")
    width: int = Field(1024, ge=256, le=2048, description="输出宽度")
    height: int = Field(1024, ge=256, le=2048, description="输出高度")
    project_id: Optional[int] = Field(None, description="关联项目 ID，可为空")
    count: int = Field(1, ge=1, le=4, description="候选图片数量，最多 4 张")
    output_mode: str = Field(
        "auto",
        pattern="^(auto|lineart|concept)$",
        description="输出模式：lineart 工程线稿 / concept 效果图 / auto 自动判断",
    )
    negative_prompt: str = Field(
        "",
        max_length=500,
        description="自定义负向提示词，留空使用模板自动生成值",
    )


class GenerateResponse(BaseModel):
    """鞋面生成结果。"""

    record_id: int
    kind: str                  # text / image
    image_url: str             # 生成图片相对 URL（多候选时为第一张）
    images: List[str] = []     # 全部候选图片 URL
    input_image_url: str = ""  # 图生时的参考图 URL
    provider: str = ""         # siliconflow / mock
    model: str = ""            # 实际使用的模型 ID
    prompt_used: str = ""      # 拼装后的正向提示词，便于前端展示与复现
    negative_prompt: str = ""  # 负向提示词
    fallback: bool = False     # 是否因模型不可用退回了占位实现
    fallback_reason: str = ""  # 退回原因（便于排查 Key / 限流问题）
    message: str = ""


# ---------------- 工艺解析 ----------------
class ImageSize(BaseModel):
    width: int
    height: int


class PieceOut(BaseModel):
    """一个裁片。

    polygon 为归一化坐标 [[x, y], ...]（0~1），可直接用于前端 2D 画布叠加与后续开版；
    pixel_polygon 为原图像素坐标，用于 2D 画布展示。
    """

    id: int
    name: str
    color: str
    polygon: List[List[float]]
    pixel_polygon: List[List[int]]
    area: float                        # 像素面积
    bbox: List[int]                    # [minx, miny, maxx, maxy]
    centroid: List[float]              # 归一化中心点


class StitchLineOut(BaseModel):
    """一段车线（直线段）。"""

    id: int
    points: List[List[float]]          # 归一化端点
    pixel_points: List[List[int]]      # 像素端点
    length_px: float


class HoleOut(BaseModel):
    """一个冲孔。"""

    id: int
    center: List[float]                # 归一化圆心
    radius: float                      # 归一化半径
    pixel_center: List[int]
    pixel_radius: int


class AnalysisSummary(BaseModel):
    piece_count: int
    stitch_count: int
    hole_count: int


class AnalysisResponse(BaseModel):
    """工艺解析结果。"""

    analysis_id: int
    source_image_url: str
    annotated_image_url: str
    image_size: ImageSize
    craft_text: str
    pieces: List[PieceOut]
    stitch_lines: List[StitchLineOut]
    holes: List[HoleOut]
    summary: AnalysisSummary


class AnalyzeFromUrlRequest(BaseModel):
    """通过已有图片 URL 发起工艺解析（如解析刚生成的鞋面图）。"""

    image_url: str = Field(..., description="已有图片相对 URL，如 /static/generated/xxx.png")
    project_id: Optional[int] = None


# ---------------- 项目管理 ----------------
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field("", max_length=2000)
    cover_image: str = ""


class ProjectUpdate(BaseModel):
    """保存项目：所有字段可选，仅更新传入的字段。"""

    name: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = Field(None, max_length=2000)
    cover_image: Optional[str] = None
    craft_result: Optional[Dict[str, Any]] = None
    meta: Optional[Dict[str, Any]] = None


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    prompt: str
    instruction: str
    input_image: str
    output_image: str
    created_at: datetime


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str
    cover_image: str
    craft_result: Optional[Dict[str, Any]] = None
    meta: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


class ProjectDetailOut(ProjectOut):
    records: List[RecordOut] = []


class ProjectListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[ProjectOut]


# ---------------- 素材库 ----------------
class MaterialTagUpdate(BaseModel):
    """手动修改素材标签（整组覆盖）。"""

    tags: List[str] = Field(default_factory=list, description="完整标签列表，覆盖原标签")


class MaterialUpdate(BaseModel):
    """修改素材信息：所有字段可选，仅更新传入的字段。"""

    name: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = Field(None, max_length=2000)
    category: Optional[str] = Field(None, max_length=60)
    tags: Optional[List[str]] = Field(None, description="标签列表，传入即覆盖")


class MaterialOut(BaseModel):
    id: int
    name: str
    description: str
    category: str
    image_url: str
    width: int
    height: int
    file_size: int
    tags: List[str]
    created_at: datetime
    updated_at: datetime


class MaterialListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[MaterialOut]


# ---------------- BOM 物料核算 ----------------
class BomPieceIn(BaseModel):
    """待核算的裁片：polygon 支持归一化(0~1)或像素坐标。"""

    name: str = Field("裁片", max_length=60)
    material: str = Field("面料", max_length=40, description="物料名称，如 面料 / 里布 / 衬布")
    polygon: List[List[float]] = Field(..., min_length=3, description="多边形顶点 [[x, y], ...]")


class BomCalculateRequest(BaseModel):
    """BOM 核算请求。

    二选一提供裁片坐标：
      - pieces + coordinate_type（直接传坐标）；
      - analysis_id（复用已有工艺解析记录中的裁片像素坐标）。
    """

    project_id: Optional[int] = None
    analysis_id: Optional[int] = None
    pieces: List[BomPieceIn] = Field(default_factory=list)
    coordinate_type: str = Field("normalized", pattern="^(normalized|pixel)$", description="坐标类型")
    image_size: Optional[ImageSize] = Field(None, description="归一化坐标必填：原图宽高")
    mm_per_pixel: float = Field(0.2, gt=0, le=10, description="像素→毫米换算系数")
    loss_rate: float = Field(0.08, ge=0, le=1, description="面料损耗系数，0.08 表示 8%")
    fabric_width_mm: float = Field(1400.0, gt=0, le=10000, description="面料门幅（毫米）")
    fabric_utilization: float = Field(0.85, gt=0, le=1, description="排料利用率")
    include_accessories: bool = True
    stitch_length_mm: Optional[float] = Field(None, ge=0, description="车线总长（毫米），缺省按周长估算")
    hole_count: Optional[int] = Field(None, ge=0, description="冲孔数量")
    # 以下单价均为可选项，缺省按 0 计算金额
    fabric_price_per_m: float = Field(0.0, ge=0)
    thread_price_per_m: float = Field(0.0, ge=0)
    hole_price_per_piece: float = Field(0.0, ge=0)
    glue_price_per_kg: float = Field(0.0, ge=0)


class BomPieceOut(BaseModel):
    name: str
    material: str
    area_mm2: float
    area_m2: float
    perimeter_mm: float


class BomItemOut(BaseModel):
    id: int
    category: str
    name: str
    spec: str
    quantity: float
    unit: str
    unit_price: float
    amount: float
    remark: str


class BomResponse(BaseModel):
    """BOM 核算结果。"""

    bom_id: int
    project_id: Optional[int] = None
    analysis_id: Optional[int] = None
    piece_count: int
    loss_rate: float
    net_area_m2: float
    gross_area_m2: float
    fabric_length_m: float
    total_cost: float
    pieces: List[BomPieceOut]
    items: List[BomItemOut]
    summary_text: str
    created_at: datetime


class BomListItem(BaseModel):
    bom_id: int
    project_id: Optional[int] = None
    analysis_id: Optional[int] = None
    piece_count: int
    loss_rate: float
    net_area_m2: float
    gross_area_m2: float
    fabric_length_m: float
    total_cost: float
    created_at: datetime


class BomListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[BomListItem]


# ---------------- 车间工单 ----------------
class WorkOrderCreate(BaseModel):
    """创建工单请求。"""

    title: str = Field(..., min_length=1, max_length=120, description="款式名称 / 工单标题")
    project_id: Optional[int] = Field(None, description="关联项目 ID")
    bom_id: Optional[int] = Field(None, description="关联 BOM 记录 ID")
    quantity: int = Field(1, ge=1, le=1000000, description="生产数量（双）")
    workshop: str = Field("", max_length=80, description="生产车间")
    priority: str = Field("normal", pattern="^(normal|urgent|critical)$", description="优先级")
    assignee: str = Field("", max_length=60, description="负责人")
    remark: str = Field("", max_length=2000, description="生产说明 / 备注")
    due_date: Optional[date] = Field(None, description="交货日期")
    status: str = Field(
        "pending",
        pattern="^(pending|in_progress|completed|cancelled)$",
        description="初始状态",
    )


class WorkOrderStatusUpdate(BaseModel):
    """更新工单状态请求。"""

    status: str = Field(
        ...,
        pattern="^(pending|in_progress|completed|cancelled)$",
        description="目标状态：pending/in_progress/completed/cancelled",
    )


class WorkOrderUpdate(BaseModel):
    """编辑工单基础信息（状态请使用状态更新接口）。"""

    title: Optional[str] = Field(None, min_length=1, max_length=120)
    project_id: Optional[int] = None
    bom_id: Optional[int] = None
    quantity: Optional[int] = Field(None, ge=1, le=1000000)
    workshop: Optional[str] = Field(None, max_length=80)
    priority: Optional[str] = Field(None, pattern="^(normal|urgent|critical)$")
    assignee: Optional[str] = Field(None, max_length=60)
    remark: Optional[str] = Field(None, max_length=2000)
    due_date: Optional[date] = None


class WorkOrderOut(BaseModel):
    id: int
    order_no: str
    title: str
    project_id: Optional[int] = None
    bom_id: Optional[int] = None
    quantity: int
    workshop: str
    priority: str
    assignee: str
    remark: str
    due_date: Optional[date] = None
    status: str
    status_updated_at: datetime
    created_at: datetime
    updated_at: datetime


class WorkOrderListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[WorkOrderOut]


class WorkOrderEventOut(BaseModel):
    """工单操作记录：一条可追溯的创建 / 编辑 / 状态流转事件。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    work_order_id: int
    action: str
    from_status: Optional[str] = None
    to_status: Optional[str] = None
    operator_id: Optional[int] = None
    operator_name: str = ""
    detail: str = ""
    created_at: datetime


class WorkOrderEventListOut(BaseModel):
    """工单操作记录列表：按发生时间倒序（最新在前）。"""

    total: int
    items: List[WorkOrderEventOut]


# ---------------- 用户与权限 ----------------
class UserRegisterRequest(BaseModel):
    """注册请求。首个注册账号会自动成为管理员。"""

    username: str = Field(
        ...,
        min_length=3,
        max_length=32,
        pattern="^[A-Za-z0-9_]+$",
        description="登录名，仅字母/数字/下划线",
    )
    password: str = Field(..., min_length=6, max_length=64, description="密码，至少 6 位")
    role: str = Field(
        "designer",
        pattern="^(designer|pattern_maker|admin)$",
        description="角色：designer / pattern_maker / admin",
    )
    display_name: str = Field("", max_length=60, description="显示名称")


class UserLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=32)
    password: str = Field(..., min_length=1, max_length=64)


class UserUpdateRequest(BaseModel):
    """管理员修改用户请求：只更新传入的字段。"""

    role: Optional[str] = Field(
        None,
        pattern="^(designer|pattern_maker|admin)$",
        description="角色：designer / pattern_maker / admin",
    )
    is_active: Optional[bool] = Field(None, description="是否启用")
    display_name: Optional[str] = Field(None, max_length=60, description="显示名称")


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    role_label: str
    is_active: bool
    created_at: datetime


class UserListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[UserOut]


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int                     # 令牌有效期（秒）
    user: UserOut


class PermissionOut(BaseModel):
    """当前用户权限校验结果。"""

    user_id: int
    username: str
    role: str
    role_label: str
    allowed_modules: List[str]          # 当前角色可访问的模块
    module_labels: Dict[str, str]       # 模块中文名
    role_matrix: Dict[str, List[str]]   # 完整角色-模块矩阵，供前端渲染菜单
