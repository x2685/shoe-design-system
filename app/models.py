"""数据库 ORM 模型：用户、项目、鞋面生成、工艺解析、素材库、BOM 物料核算、车间工单。"""
from datetime import datetime

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    """系统用户：设计师 / 工厂版师 / 管理员。"""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(32), nullable=False, unique=True, index=True)  # 登录名（统一小写）
    password_hash = Column(String(256), nullable=False)                     # PBKDF2 密码哈希
    role = Column(String(20), nullable=False, default="designer", index=True)  # designer / pattern_maker / admin
    display_name = Column(String(60), default="")                            # 显示名称
    is_active = Column(Boolean, default=True, nullable=False)                # 是否启用
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class Project(Base):
    """设计项目：一个项目可包含多次鞋面生成与工艺解析记录。"""

    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)   # 项目名称
    description = Column(Text, default="")                   # 项目描述
    cover_image = Column(String(512), default="")            # 封面图相对 URL
    craft_result = Column(Text, default="")                  # 最近一次工艺解析结果 JSON
    meta = Column(Text, default="")                          # 其他设计数据 JSON，供前端扩展
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    records = relationship(
        "DesignRecord",
        back_populates="project",
        cascade="all, delete-orphan",
    )


class DesignRecord(Base):
    """鞋面生成记录（文生 text / 图生 image）。"""

    __tablename__ = "design_records"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    kind = Column(String(16), nullable=False)       # text / image
    prompt = Column(Text, default="")               # 文生使用的提示词
    instruction = Column(Text, default="")          # 图生使用的修改指令
    input_image = Column(String(512), default="")   # 图生参考图 URL
    output_image = Column(String(512), default="")  # 生成结果 URL
    created_at = Column(DateTime, default=datetime.now)

    project = relationship("Project", back_populates="records")


class AnalysisRecord(Base):
    """工艺解析记录（裁片 / 车线 / 冲孔）。"""

    __tablename__ = "analysis_records"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    source_image = Column(String(512), default="")     # 原始鞋面图 URL
    annotated_image = Column(String(512), default="")  # 标注图 URL
    result_json = Column(Text, default="")             # 完整解析结果 JSON
    created_at = Column(DateTime, default=datetime.now)


class Material(Base):
    """素材库：上传的鞋样图片，带自动生成 / 手动维护的标签。"""

    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)  # 素材名称
    description = Column(Text, default="")                  # 素材描述
    category = Column(String(60), default="", index=True)   # 素材分类（手动维护）
    image_url = Column(String(512), default="")             # 图片相对 URL
    width = Column(Integer, default=0)                      # 图片宽度（像素）
    height = Column(Integer, default=0)                     # 图片高度（像素）
    file_size = Column(Integer, default=0)                  # 文件大小（字节）
    tags = Column(Text, default="[]")                       # 标签 JSON 数组
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class BomRecord(Base):
    """BOM 物料核算记录：裁片面积、损耗、面料用量与辅料预估。"""

    __tablename__ = "bom_records"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_records.id"), nullable=True, index=True)
    piece_count = Column(Integer, default=0)          # 裁片数量
    loss_rate = Column(Float, default=0.0)            # 面料损耗系数（0.08 表示 8%）
    mm_per_pixel = Column(Float, default=0.2)         # 像素换算毫米系数
    fabric_width_mm = Column(Float, default=1400.0)   # 面料门幅（毫米）
    fabric_utilization = Column(Float, default=0.85)  # 排料利用率
    net_area_m2 = Column(Float, default=0.0)          # 净面积（平方米）
    gross_area_m2 = Column(Float, default=0.0)        # 含损耗面积（平方米）
    fabric_length_m = Column(Float, default=0.0)      # 面料估算长度（米）
    total_cost = Column(Float, default=0.0)           # 预估金额
    pieces_json = Column(Text, default="[]")          # 裁片明细 JSON
    summary_text = Column(Text, default="")           # 核算说明文字
    created_at = Column(DateTime, default=datetime.now)

    items = relationship(
        "BomItem",
        back_populates="record",
        cascade="all, delete-orphan",
    )


class BomItem(Base):
    """BOM 物料明细行（面料 / 辅料）。"""

    __tablename__ = "bom_items"

    id = Column(Integer, primary_key=True, index=True)
    bom_id = Column(Integer, ForeignKey("bom_records.id"), nullable=False, index=True)
    category = Column(String(16), default="面料")  # 面料 / 辅料
    name = Column(String(80), default="")          # 物料名称
    spec = Column(String(200), default="")         # 规格说明
    quantity = Column(Float, default=0.0)          # 用量
    unit = Column(String(16), default="")          # 单位：米 / 个 / kg
    unit_price = Column(Float, default=0.0)        # 单价
    amount = Column(Float, default=0.0)            # 金额
    remark = Column(Text, default="")              # 备注

    record = relationship("BomRecord", back_populates="items")


class WorkOrder(Base):
    """车间生产工单。"""

    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(40), nullable=False, unique=True, index=True)  # 工单号
    title = Column(String(120), nullable=False, index=True)                 # 款式名称 / 工单标题
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    bom_id = Column(Integer, ForeignKey("bom_records.id"), nullable=True, index=True)
    quantity = Column(Integer, default=1)             # 生产数量（双）
    workshop = Column(String(80), default="", index=True)  # 生产车间
    priority = Column(String(16), default="normal")   # normal / urgent / critical
    assignee = Column(String(60), default="")         # 负责人
    remark = Column(Text, default="")                 # 生产说明 / 备注
    due_date = Column(Date, nullable=True)            # 交货日期
    status = Column(String(16), default="pending", index=True)  # pending / in_progress / completed / cancelled
    status_updated_at = Column(DateTime, default=datetime.now)  # 最近状态变更时间
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    events = relationship(
        "WorkOrderEvent",
        back_populates="work_order",
        cascade="all, delete-orphan",
        order_by="WorkOrderEvent.created_at.asc(), WorkOrderEvent.id.asc()",
    )


class WorkOrderEvent(Base):
    """车间工单操作审计事件：创建、编辑与状态流转的可追溯记录。"""

    __tablename__ = "work_order_events"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id"), nullable=False, index=True)
    action = Column(String(32), nullable=False)                # created / updated / status_changed
    from_status = Column(String(16), nullable=True)            # 状态变更前状态；非状态类事件为空
    to_status = Column(String(16), nullable=True)              # 状态变更后状态 / 创建时的初始状态
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    operator_name = Column(String(60), nullable=False, default="")  # 操作人姓名快照
    detail = Column(Text, nullable=False, default="")          # 事件说明（如本次编辑的字段）
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    work_order = relationship("WorkOrder", back_populates="events")
