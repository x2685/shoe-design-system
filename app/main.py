"""鞋绘智搭 FastAPI 服务入口。"""
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import API_PREFIX, STATIC_DIR, STATIC_URL
from .database import Base, engine
from .routers import analyze, auth, bom, generate, materials, projects, users, work_orders
from .security import require_roles

# 首次启动自动建表（轻量项目直接使用 create_all）
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="鞋绘智搭 API",
    version="0.5.0",
    description=(
        "鞋面文生 / 图生生成、工艺解析、项目与素材库管理、BOM 核算、车间工单、"
        "用户权限（设计师 / 工厂版师 / 管理员）。"
    ),
)

# 开发阶段允许跨域，便于前端直接联调
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态资源：生成图、上传原图、标注图
app.mount(STATIC_URL, StaticFiles(directory=str(STATIC_DIR)), name="static")

# 认证接口公开；其余业务接口按角色白名单限制访问
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(
    users.router,
    prefix=API_PREFIX,
    dependencies=[Depends(require_roles("admin"))],
)
app.include_router(
    generate.router,
    prefix=API_PREFIX,
    dependencies=[Depends(require_roles("designer", "admin"))],
)
app.include_router(
    analyze.router,
    prefix=API_PREFIX,
    dependencies=[Depends(require_roles("designer", "pattern_maker", "admin"))],
)
app.include_router(
    projects.router,
    prefix=API_PREFIX,
    dependencies=[Depends(require_roles("designer", "admin"))],
)
app.include_router(
    materials.router,
    prefix=API_PREFIX,
    dependencies=[Depends(require_roles("designer", "pattern_maker", "admin"))],
)
app.include_router(
    bom.router,
    prefix=API_PREFIX,
    dependencies=[Depends(require_roles("pattern_maker", "admin"))],
)
app.include_router(
    work_orders.router,
    prefix=API_PREFIX,
    dependencies=[Depends(require_roles("pattern_maker", "admin"))],
)


@app.get("/", tags=["系统"], summary="服务信息")
def root():
    return {
        "name": "鞋绘智搭 API",
        "version": "0.5.0",
        "docs": "/docs",
        "api_prefix": API_PREFIX,
        "auth": "业务接口需 Bearer 令牌，登录见 POST /api/v1/auth/login",
    }


@app.get("/health", tags=["系统"], summary="健康检查")
def health():
    return {"status": "ok"}
