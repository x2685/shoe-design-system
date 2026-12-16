"""全局配置：目录、数据库连接、静态资源、图像处理、模型接入与认证参数。"""
import os
from pathlib import Path

# 项目根目录（app 目录的上一级）
BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """读取项目根目录 .env（极简实现，不引入额外依赖）。

    支持 KEY=VALUE、# 注释、export 前缀与成对引号；
    已经存在的环境变量优先，方便命令行临时覆盖。
    """
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


_load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"                 # SQLite 数据库文件目录
STATIC_DIR = BASE_DIR / "static"             # 静态资源根目录（对外挂载到 /static）
UPLOAD_DIR = STATIC_DIR / "uploads"          # 用户上传的原始图片
GENERATED_DIR = STATIC_DIR / "generated"     # 模型生成的鞋面图片
ANALYZED_DIR = STATIC_DIR / "analyzed"       # 工艺解析标注图
MATERIALS_DIR = STATIC_DIR / "materials"     # 素材库图片

# 启动时确保各类目录存在，避免首次运行报错
for _dir in (DATA_DIR, UPLOAD_DIR, GENERATED_DIR, ANALYZED_DIR, MATERIALS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# SQLite 连接串（绝对路径，避免工作目录切换导致找不到库文件）
# 默认 data/shoe_design.db；测试或临时环境可用 SHOE_DATABASE_URL 覆盖
DATABASE_URL = (
    os.getenv("SHOE_DATABASE_URL", "").strip()
    or f"sqlite:///{(DATA_DIR / 'shoe_design.db').as_posix()}"
)

API_PREFIX = "/api/v1"
STATIC_URL = "/static"

# 上传与图像处理限制
MAX_UPLOAD_MB = 15          # 单个上传文件大小上限
MAX_IMAGE_SIDE = 1600       # 处理前统一缩放到最大边长，避免大图拖慢识别

# 工艺解析模拟参数（后续接入训练模型时可移除）
MM_PER_PIXEL = 0.2          # 像素换算毫米的粗略系数，仅用于生成工艺文字描述

# 认证配置（生产环境请通过环境变量覆盖默认密钥）
SECRET_KEY = os.getenv("SHOE_SECRET_KEY", "shoe-design-dev-secret-key-change-me")
TOKEN_EXPIRE_MINUTES = int(os.getenv("SHOE_TOKEN_EXPIRE_MINUTES", "1440"))


# ---------------- 图像生成（真实模型接入） ----------------
# mock：本地占位实现；siliconflow：硅基流动图像 API
IMAGE_PROVIDER = os.getenv("IMAGE_PROVIDER", "mock").strip().lower()
IMAGE_REQUEST_TIMEOUT = int(os.getenv("IMAGE_REQUEST_TIMEOUT", "180"))
# 线稿生成后是否做纯黑白净化（真实模型输出常有灰底和抗锯齿灰边）
IMAGE_CLEAN_LINE_ART = os.getenv("IMAGE_CLEAN_LINE_ART", "1") == "1"

SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY", "").strip()
SILICONFLOW_BASE_URL = os.getenv(
    "SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1"
).rstrip("/")
SILICONFLOW_TEXT2IMAGE_MODEL = os.getenv(
    "SILICONFLOW_TEXT2IMAGE_MODEL", "Kwai-Kolors/Kolors"
).strip()
SILICONFLOW_EDIT_MODEL = os.getenv(
    "SILICONFLOW_EDIT_MODEL", "Qwen/Qwen-Image-Edit-2509"
).strip()
SILICONFLOW_IMAGE_SIZE = os.getenv("SILICONFLOW_IMAGE_SIZE", "1024x1024").strip()
# 1：请求去掉“AI 生成”显式水印。本项目生成的图片会继续做线稿净化 / 矢量化等下游处理，
# 按平台规则可以关闭；对外交付的最终图片请自行加 AI 生成标识。
SILICONFLOW_DISABLE_WATERMARK = os.getenv("SILICONFLOW_DISABLE_WATERMARK", "1") == "1"


# ---------------- 火山方舟（Doubao-Seedream） ----------------
ARK_API_KEY = os.getenv("ARK_API_KEY", "").strip()
ARK_BASE_URL = os.getenv(
    "ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"
).rstrip("/")
# Seedream 4.0 有 200 张免费额度；追求质量可换 doubao-seedream-5-5-261028
ARK_IMAGE_MODEL = os.getenv("ARK_IMAGE_MODEL", "doubao-seedream-4-0-20260415").strip()
# 支持 1K / 2K / 4K 或具体宽高（如 2048x2048）
ARK_IMAGE_SIZE = os.getenv("ARK_IMAGE_SIZE", "2K").strip()
ARK_WATERMARK = os.getenv("ARK_WATERMARK", "0") == "1"


# ---------------- 提示词解析（DeepSeek） ----------------
LLM_PROMPT_ENABLED = os.getenv("LLM_PROMPT_ENABLED", "1") == "1"
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip()
LLM_REQUEST_TIMEOUT = int(os.getenv("LLM_REQUEST_TIMEOUT", "45"))
