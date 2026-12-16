"""文件存储与静态资源 URL 处理。"""
import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from ..config import MAX_UPLOAD_MB, STATIC_DIR


def save_pil_image(image: Image.Image, directory: Path, prefix: str = "img") -> str:
    """把 PIL 图片保存为 PNG，返回可直接访问的相对 URL。"""
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{prefix}_{uuid.uuid4().hex[:12]}.png"
    path = directory / filename
    image.save(path, format="PNG")
    return make_static_url(path)


def make_static_url(path: Path) -> str:
    """把磁盘绝对路径转换为 /static/... 形式的 URL（统一使用正斜杠）。"""
    rel = path.resolve().relative_to(STATIC_DIR.resolve()).as_posix()
    return f"/static/{rel}"


def load_upload_image(upload) -> Image.Image:
    """读取 UploadFile 并转换为 RGB 图片，处理大小与格式异常。"""
    data = upload.file.read()
    if not data:
        raise ValueError("上传文件为空")
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError(f"图片过大，最大支持 {MAX_UPLOAD_MB}MB")
    try:
        image = Image.open(BytesIO(data))
        image.load()
    except UnidentifiedImageError as exc:
        raise ValueError("无法识别的图片格式") from exc
    return image.convert("RGB")


def resolve_static_url(url: str) -> Path:
    """把 /static/... URL 还原为磁盘路径，并做越权访问校验。"""
    prefix = "/static/"
    if not url.startswith(prefix):
        raise ValueError("图片地址必须以 /static/ 开头")
    target = (STATIC_DIR / url[len(prefix):]).resolve()
    static_root = STATIC_DIR.resolve()
    if target != static_root and static_root not in target.parents:
        raise ValueError("非法的图片地址")
    if not target.exists():
        raise ValueError("图片不存在")
    return target


def load_image_file(path: Path) -> Image.Image:
    """读取磁盘图片为 RGB。"""
    try:
        return Image.open(path).convert("RGB")
    except UnidentifiedImageError as exc:
        raise ValueError("图片文件无法解析") from exc
