# 鞋绘智搭 · 前端

Vue 3 + Element Plus 前端，对接鞋绘智搭 FastAPI 后端。

> 完整项目目录、依赖清单、部署手册、测试流程与迭代方向见根目录
> [`README.md`](../README.md)。本文仅保留前端快速启动说明。

## 已实现页面

- `/` 首页大屏（Liquid Glass 浮动导航、轮播、底部分段胶囊、设计空间卡片）
- `/login` 登录页（设计师 / 工厂版师 / 管理员）
- `/register` 注册页（设计师 / 工厂版师；首个账号自动成为管理员）
- `/projects` 项目列表页（检索、分页、新建项目）
- `/projects/:id` 设计师工作台
  - 左侧：模板库、文生鞋面、参考图生成、项目版本
  - 中间：2D 画布（框选、局部重绘、拖拽标记）
  - 右侧：工艺解析（裁片 / 车线 / 冲孔 / 风险提示）
- `/materials` 素材库（上传、自动标签、检索、作为参考图进入工作台）
- `/bom` BOM 物料核算（裁片来源、面料 / 辅料、损耗、CSV 导出）
- `/work-orders` 车间工单（预览、编辑、下发、状态流转、工单 / 工艺 PDF）

UI 风格：简约工业风（深色导航、钢灰质感、安全橙强调色、等宽字体标签、蓝图网格）。

## 快速启动

### 1. 启动后端

在仓库根目录执行：

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. 初始化账号

可以直接在登录页点击「注册设计师 / 工厂版师」创建账号（首个账号自动成为管理员），
也可以调用后端接口（以下为可选方式）：

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"admin\",\"password\":\"admin123\",\"display_name\":\"系统管理员\"}"
```

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问 <http://127.0.0.1:5173>。

Vite 代理已经配置：

- `/api` → `http://127.0.0.1:8000`
- `/static` → `http://127.0.0.1:8000`

跨域部署可复制 `.env.example` 为 `.env.local`，按需设置 `VITE_API_BASE`。

## 角色可见性

| 页面 / 功能 | 设计师 | 工厂版师 | 管理员 |
| --- | --- | --- | --- |
| 项目 / 设计工作台 | ✓ | — | ✓ |
| 素材库 | ✓ | ✓ | ✓ |
| BOM 核算 | — | ✓ | ✓ |
| 车间工单 | — | ✓ | ✓ |

工厂版师访问项目地址会自动跳转素材库；BOM / 工单对设计师隐藏并禁止直达。

## 构建与部署

```bash
npm run build
npm run preview
```

构建产物在 `dist/`。生产部署需由 Nginx 等静态服务器托管，并将 `/api`、`/static`
反向代理到 FastAPI；history 路由需配置 `try_files $uri $uri/ /index.html;`。

## 说明

- 登录令牌存储于 `localStorage`，请求自动携带 `Authorization: Bearer <token>`。
- 令牌失效（401）自动清理登录态并跳转登录页。
- 工作台自动恢复项目 `meta.last_workbench` 与最近一次工艺解析结果。
- 工作台编辑中的改动会按项目防抖写入 `localStorage` 草稿，刷新或重进项目时可选择恢复或丢弃；保存版本后会清理草稿，有未保存改动离开页面时会二次确认。
- 首页轮播图为本地示例素材（`public/images/hero-01~03.jpg`），可替换为品牌图片。
- 工艺 PDF 通过浏览器打印窗口“另存为 PDF”；工单 PDF 由后端直接生成。
- 素材库 / BOM 的删除接口后端已具备，当前前端未提供删除入口。
- 完整部署、测试步骤与已知局限见根目录 README。
