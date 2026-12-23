# 鞋绘智搭 · 全栈项目手册

鞋面设计、工艺解析、2D 画布、360° 3D 鞋款预览、BOM 核算与车间工单的一体化示例项目。

- 后端：FastAPI + SQLAlchemy + SQLite + Pillow / OpenCV / Shapely / ReportLab
- 生成能力：默认本地占位，可通过 `.env` 切换硅基流动真实图像模型；DeepSeek 负责结构化提示词
- 前端：Vue 3 + Element Plus + Vite + Three.js（工作台 360° 3D 鞋款预览）
- 版本：后端 `0.5.0`，前端 `0.1.0`

> 图像生成、工艺识别、素材标签与 BOM 辅料估算目前均为**占位 / 模拟实现**，
> 已预留模型与系统替换点；业务接口和前端协议保持稳定。

---

## 1. 完整项目目录树

```
鞋/
├── app/                              # FastAPI 后端
│   ├── __init__.py
│   ├── main.py                       # 入口：CORS、静态资源、路由注册、角色限制、自动建表
│   ├── config.py                     # 路径、数据库、上传限制、令牌配置
│   ├── database.py                   # SQLAlchemy 引擎 / 会话 / Base
│   ├── models.py                     # User / Project / DesignRecord / AnalysisRecord
│   │                                 # Material / BomRecord / BomItem / WorkOrder
│   ├── schemas.py                    # Pydantic 请求与响应模型
│   ├── security.py                   # PBKDF2 密码哈希、JWT 令牌、角色依赖
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py                   # 注册、登录、当前用户、权限矩阵
│   │   ├── generate.py               # 文生鞋面、图生鞋面
│   │   ├── analyze.py                # 工艺解析（上传图 / URL）
│   │   ├── projects.py               # 项目新建、保存、列表、详情、删除
│   │   ├── materials.py              # 素材上传、自动 / 手动标签、检索
│   │   ├── bom.py                    # BOM 核算、记录列表 / 详情 / 删除 / CSV 导出
│   │   └── work_orders.py            # 工单创建、编辑、状态、操作记录、查询、PDF
│   ├── services/
│   │   ├── __init__.py
│   │   ├── image_model.py            # 文生 / 图生图像模型占位，预留替换点
│   │   ├── craft_analysis.py         # 裁片 / 车线 / 冲孔模拟识别
│   │   ├── material_tags.py          # 素材标签自动生成
│   │   ├── bom_calc.py               # 面积 / 损耗 / 辅料估算
│   │   ├── work_order_pdf.py         # 工单 PDF 生成（ReportLab）
│   │   └── storage.py                # 图片落盘与 /static URL
│   └── utils/
│       ├── __init__.py
│       └── images.py                 # 字体、缩放、颜色工具
│
├── frontend/                         # Vue 3 前端
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js                # /api、/static 代理；Element Plus 按需引入与 vendor / three 分包
│   ├── .env.example                  # VITE_API_BASE
│   ├── .gitignore
│   ├── README.md                     # 前端快速启动说明
│   ├── public/
│   │   ├── favicon.svg
│   │   ├── images/                   # 首页轮播图 hero-01/02/03.jpg
│   │   └── models/                   # 3D 鞋款 GLB（板鞋 / 训练鞋 / 短靴）与 LICENSES.md
│   └── src/
│       ├── main.js                   # Pinia / Router 初始化（Element Plus 组件按需自动导入）
│       ├── App.vue                   # 根组件：el-config-provider 中文语言包
│       ├── api/
│       │   ├── http.js               # axios、Bearer、401/403 统一处理
│       │   ├── auth.js
│       │   ├── generate.js
│       │   ├── projects.js
│       │   ├── materials.js
│       │   ├── bom.js
│       │   └── workOrders.js
│       ├── components/
│       │   └── workbench/
│       │       ├── CanvasStage.vue   # 2D 画布、框选、标记拖拽、重绘图层
│       │       ├── ModelViewer.vue   # 360° 3D 鞋款预览（Three.js / GLTFLoader / OrbitControls）
│       │       └── AnalysisPanel.vue # 工艺解析结果与风险提示
│       ├── data/
│       │   ├── workbenchTemplates.js # 文生图模板
│       │   ├── shoeModels.js         # 3D 鞋款与配色配置
│       │   └── workOrderMeta.js      # 工单状态 / 优先级元数据
│       ├── layouts/
│       │   └── AppShell.vue          # 顶栏与页面外壳
│       ├── router/
│       │   └── index.js              # 路由与角色守卫
│       ├── stores/
│       │   └── auth.js               # 登录态与角色权限
│       ├── styles/
│       │   ├── main.css
│       │   ├── home.css              # Liquid Glass 首页大屏
│       │   ├── workbench.css
│       │   ├── modelViewer.css       # 3D 预览样式
│       │   ├── materials.css
│       │   ├── bom.css
│       │   └── workOrders.css
│       ├── utils/
│       │   ├── canvas.js             # 画布合成 / 裁剪 / 导出
│       │   └── format.js             # 时间、编号、数值、文件大小
│       └── views/
│           ├── HomeView.vue          # 首页大屏：轮播、玻璃导航、分段胶囊
│           ├── LoginView.vue
│           ├── RegisterView.vue
│           ├── ProjectsView.vue
│           ├── DesignerWorkbenchView.vue  # 设计师工作台（2D 画布 + 360° 3D 预览）
│           ├── MaterialsLibraryView.vue
│           ├── BomCalculatorView.vue
│           └── WorkOrdersView.vue
│
├── static/                           # 对外挂载 /static
│   ├── uploads/                      # 上传原图
│   ├── generated/                    # 生成图
│   ├── analyzed/                     # 工艺解析标注图
│   └── materials/                    # 素材库图片
│   （目录内 .gitkeep 占位，运行后产生图片）
│
├── data/                             # 运行时 SQLite：data/shoe_design.db
├── requirements.txt
├── README.md                         # 本手册
└── .gitignore
```

---

## 2. 依赖清单

### 2.1 后端 `requirements.txt`

```text
fastapi>=0.110,<1.0
uvicorn[standard]>=0.27
pydantic>=2.6
python-multipart>=0.0.9
sqlalchemy>=2.0
pillow>=10.0
opencv-python>=4.9
numpy>=1.26
shapely>=2.0
reportlab>=4.0
```

### 2.2 前端 `frontend/package.json`

```json
{
  "name": "shoe-design-frontend",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "@element-plus/icons-vue": "^2.3.1",
    "axios": "^1.7.9",
    "element-plus": "~2.9.3",
    "pinia": "^2.3.0",
    "three": "^0.188.0",
    "vue": "^3.5.13",
    "vue-router": "^4.5.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.2.1",
    "unplugin-auto-import": "^21.1.0",
    "unplugin-vue-components": "^32.1.0",
    "vite": "^6.0.7"
  }
}
```

> 建议 Python 3.10 ~ 3.12（OpenCV 轮子兼容性最好），Node.js 20 LTS（18+ 亦可）。

---

## 3. 本地部署

### 3.1 环境要求

- Python 3.10 ~ 3.12
- Node.js 18+（推荐 20 LTS）与 npm
- 现代浏览器（Chrome / Edge / Firefox / Safari）
- 端口：后端 `8000`，前端 `5173`

### 3.2 启动后端

```bash
cd 鞋

python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

说明：

- 首次启动自动创建 `data/shoe_design.db` 与 `static/*` 子目录。
- Swagger：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>
- 生产环境请设置令牌密钥：

```bash
# Windows PowerShell
$env:SHOE_SECRET_KEY="your-strong-secret"
$env:SHOE_TOKEN_EXPIRE_MINUTES="1440"
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Linux / macOS
export SHOE_SECRET_KEY="your-strong-secret"
export SHOE_TOKEN_EXPIRE_MINUTES=1440
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> PowerShell 若禁止执行脚本，可先执行
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`，
> 或使用 `.venv\Scripts\activate.bat`。

### 3.3 启动前端

```bash
cd frontend
npm install
npm run dev
```

浏览器访问：<http://127.0.0.1:5173>

Vite 已配置代理：

- `/api` → `http://127.0.0.1:8000`
- `/static` → `http://127.0.0.1:8000`

跨域部署时可复制 `.env.example` 为 `.env.local`，设置 `VITE_API_BASE` 为后端完整地址。

### 3.4 初始化账号

前端登录页提供「注册设计师 / 工厂版师」入口，也可以直接调用后端接口。**首个注册账号自动成为管理员。**

```bash
# 管理员（首个账号）
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"admin\",\"password\":\"admin123\",\"display_name\":\"系统管理员\"}"

# 设计师
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"alice\",\"password\":\"alice123\",\"role\":\"designer\",\"display_name\":\"Alice\"}"

# 工厂版师
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"bob\",\"password\":\"bob12345\",\"role\":\"pattern_maker\",\"display_name\":\"Bob\"}"
```

> 以上密码仅用于本地开发。首次注册后，新增管理员账号必须携带管理员令牌。

### 3.5 生产构建

前端：

```bash
cd frontend
npm run build      # 输出 dist/
npm run preview    # 本地预览构建结果
```

Nginx 参考：

```nginx
server {
    listen 80;
    server_name _;

    root /path/to/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }
    location /static/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }
}
```

后端生产启动：

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> 当前使用 SQLite，建议单进程部署。多 worker / 高并发场景请先迁移到 PostgreSQL。

### 3.6 常见问题

| 问题 | 处理 |
| --- | --- |
| `npm` / `node` 不存在 | 安装 Node.js 20 LTS 后重新打开终端 |
| `pip install` 时 OpenCV 失败 | 使用 Python 3.10~3.12，或升级 pip |
| 前端接口 401 | 令牌失效，重新登录；检查后端 8000 端口 |
| 前端接口 403 | 当前角色无该模块权限，切换管理员 / 对应角色 |
| 静态图片 404 | 确认 `/static` 代理正常，图片位于 `static/` 下 |
| 工艺单 PDF 未弹出 | 浏览器拦截弹窗，允许弹窗后重试 |
| 中文 PDF 乱码 | 后端优先使用系统字体，缺失时回退 STSong-Light |
| 上传失败 | 单文件上限 15MB，且必须为可解析图片 |

---

## 4. 角色与接口速览

| 模块 | designer | pattern_maker | admin |
| --- | --- | --- | --- |
| 登录 / 权限 | ✓ | ✓ | ✓ |
| 用户管理 | — | — | ✓ |
| 项目管理 | ✓ | — | ✓ |
| 鞋面生成 | ✓ | — | ✓ |
| 工艺解析 | ✓ | ✓ | ✓ |
| 素材库 | ✓ | ✓ | ✓ |
| BOM 核算 | — | ✓ | ✓ |
| 车间工单 | — | ✓ | ✓ |

主要接口（均以 `/api/v1` 为前缀）：

- 认证：`POST /auth/register`、`POST /auth/login`、`GET /auth/me`、`GET /auth/permissions`
- 用户管理（仅管理员）：`GET /users`、`GET /users/{id}`、`PATCH /users/{id}`
- 生成：`POST /generate/text`、`POST /generate/image`
- 解析：`POST /analyze`、`POST /analyze/from-url`
- 项目：`GET/POST /projects`、`GET/PUT/DELETE /projects/{id}`
- 素材：`POST /materials/upload`、`GET /materials`、`GET /materials/tags`、`PUT /materials/{id}/tags`
- BOM：`POST /bom/calculate`、`GET /bom`、`GET /bom/{id}`、`DELETE /bom/{id}`、`GET /bom/{id}/csv`
- 工单：`POST /work-orders`、`GET /work-orders`、`GET /work-orders/{id}`、`PUT /work-orders/{id}`、`PATCH /work-orders/{id}/status`、`GET /work-orders/{id}/events`、`GET /work-orders/{id}/pdf`、`GET /work-orders/{id}/process-pdf`

  其中 `GET /work-orders/{id}/events` 返回该工单的操作记录，按发生时间倒序（最新在前），响应结构为 `{ "total": n, "items": [...] }`。每条记录包含 `action`（`created` / `updated` / `status_changed`）、`from_status`、`to_status`、`operator_id`、`operator_name`（姓名快照）、`detail` 与 `created_at`。权限沿用车间工单模块：未登录 401、设计师 403，版师 / 管理员可访问；工单不存在返回 404。

  其中 `PATCH /work-orders/{id}/status` 的状态迁移由服务端强校验：仅允许 `pending → in_progress`、`pending → cancelled`、`in_progress → completed`、`in_progress → cancelled`、`cancelled → pending`；提交与当前相同的状态按幂等处理（200、刷新 `status_updated_at`、不写事件）；其余迁移返回 409 且不产生任何写入。

  `GET /work-orders/{id}/pdf` 与 `GET /work-orders/{id}/process-pdf` 均由后端 ReportLab 直接生成 PDF（`application/pdf`），下载文件名分别为 `工单_{order_no}.pdf`、`工艺单_{order_no}.pdf`（含 ASCII 兜底与 RFC 5987 中文文件名）。工艺 PDF 汇总工单基本信息、关联项目的工艺解析（摘要 / 说明 / 裁片表）与关联 BOM 的物料清单；项目或 BOM 缺失、`craft_result` / `pieces_json` 为空或 JSON 非法时按空数据处理，仍返回可下载的 PDF。

---

## 5. 完整测试操作手册

> 测试前请确保后端与前端已启动，并已注册管理员、设计师、工厂版师账号。
> 下面以三套账号为例：`admin/admin123`、`alice/alice123`、`bob/bob12345`。

### 流程总览

```
登录 → 新建项目 → 生成鞋面 → 2D 画布编辑 → 工艺解析
     → 保存版本 → BOM 核算 → 工单下发 → 导出 PDF / CSV
```

### 5.1 登录

1. 打开首页 <http://127.0.0.1:5173/>，可先查看轮播与设计空间；点击顶部「登入注册」进入登录。
2. 如需新账号：在登录页点击「注册设计师 / 工厂版师」，填写账号、角色与密码；首个注册账号自动成为管理员。
3. 使用设计师 `alice` 登录（项目模块只对设计师 / 管理员开放）。
4. 工厂版师 `bob` 登录后会进入素材库，导航中不显示 PROJECTS。

### 5.2 新建项目

1. 进入 `PROJECTS` 项目列表。
2. 点击「新建项目」，填写名称（如「春季网布跑鞋」）与描述。
3. 创建后在项目卡片点击「打开」进入设计师工作台。

### 5.3 生成鞋面

工作台左侧提供两种方式：

- 文生鞋面：选择模板或将提示词改为「轻量网布跑鞋鞋面，侧面冲孔」→「生成鞋面」。
- 图生鞋面：上传参考图，填写修改指令（如「改成高帮并增加侧面冲孔」）→「按参考图生成」。

也可以从素材库选择素材，点击「作为参考图」，选择目标项目后自动载入工作台参考图区域。

预期：中间 2D 画布出现白底鞋面线稿；状态栏显示图片尺寸。

### 5.4 工艺解析

1. 点击画布上方「工艺解析」。
2. 等待右侧面板出现：
   - 标注图（裁片多边形、车线、冲孔）
   - 裁片 / 车线 / 冲孔数量
   - 风险提示
   - 裁片清单（名称、面积、顶点数）
   - 工艺文字说明

预期：解析成功后，项目 `craft_result` 自动保存，重新进入工作台仍可看到最近一次结果。

### 5.5 2D 画布与 3D 预览（可选）

- 框选区域 → 输入局部重绘指令 →「局部重绘」；选区内会叠加新的重绘图层。
- 「添加标记」工具：在画布点击添加冲孔 / 车线 / 裁片 / 风险标记；拖动调整位置，双击删除。
- 「保存版本」：保存当前基础图、重绘图层、标记、提示词与解析摘要；可在左侧版本列表载入。

**3D 预览**

- 点击工作台中间工具栏的「3D 预览」标签，首次进入时加载经典板鞋模型；可切换「经典板鞋」「轻量训练鞋」「工装短靴」三款模型。
- 拖动鼠标（或触摸）可 360° 旋转模型，滚轮缩放；「重置视角」恢复初始构图，「自动旋转」可开关。
- 经典板鞋支持在配色区切换 `Midnight` / `Beach` / `Street` 三种材质变体；3D 预览与 2D 画布的编辑、保存版本互不影响。
- 模型素材的来源与许可见 [`frontend/public/models/LICENSES.md`](frontend/public/models/LICENSES.md)。

### 5.6 BOM 物料核算

使用 `admin` 或 `bob` 登录，点击顶部 `BOM`。

**管理员（可读取项目解析）**

1. 裁片来源选择「项目解析」。
2. 选择刚才的项目，等待读取裁片数量与标注缩略图。
3. 设置损耗率（默认 8%）、像素系数（0.2）、门幅（1400mm）、利用率（85%）。
4. 点击「核算 BOM」。

**工厂版师（无项目模块权限）**

1. 裁片来源仅显示「上传解析」。
2. 上传同一张鞋面图，点击「解析裁片」。
3. 解析完成后点击「核算 BOM」。

预期结果：

- 摘要：净面积、含损耗面积、面料用量、预估金额。
- 面料用量表、辅料清单（缝纫线 / 冲孔配件 / 粘合胶）。
- 损耗预估条与裁片明细。
- 点击「导出 CSV」由后端生成并下载物料清单（文件名 `BOM_{id}_{YYYYMMDD}.csv`，UTF-8 带 BOM，可用 Excel / WPS 直接打开中文）。
- 核算记录出现在左下历史列表，点击记录可载入历史结果。
- 点击历史记录右侧的删除按钮并二次确认可删除记录；若删除的是当前展示的结果，会同时清空结果与导出按钮；当前页删空且页码大于 1 时自动回到上一页。

### 5.7 工单下发与状态

使用 `admin` 或 `bob` 登录，点击顶部 `ORDERS`。

1. 点击「新建 / 下发工单」。
2. 填写：款式标题、数量、车间、优先级、负责人、交期、生产说明。
3. 管理员可关联项目与 BOM；工厂版师仅可关联 BOM（项目字段隐藏）。
4. 点击「下发工单」并确认。
5. 创建成功自动打开工单预览抽屉。

状态流转（服务端强校验，与前端按钮约束保持一致）：

| 当前状态 | 允许的目标状态 | 对应操作 |
| --- | --- | --- |
| `pending` 待生产 | `in_progress` 生产中、`cancelled` 已取消 | 开始生产、取消工单 |
| `in_progress` 生产中 | `completed` 已完成、`cancelled` 已取消 | 标记完成、取消工单 |
| `completed` 已完成 | 无 | 已完成无后续状态操作 |
| `cancelled` 已取消 | `pending` 待生产 | 恢复待生产 |

- 迁移规则在服务端 `PATCH /api/v1/work-orders/{id}/status` 处生效，绕过前端按钮直接调用 API 同样会被拦截。
- 非法迁移返回 `409`，`detail` 为可读中文，如 `工单状态不能从「待生产」变更为「已完成」`；请求被拒绝时工单状态、`status_updated_at` 与操作记录均保持不变，不会出现部分写入。
- 提交与当前相同的状态视为幂等更新：返回 `200` 并刷新 `status_updated_at`，但不写入 `status_changed` 事件。
- 未知状态值仍返回 `422`；未登录 `401`、设计师 `403`、工单不存在 `404` 的行为不变。

编辑：

- 在工单预览抽屉点击「编辑工单」，修改数量、车间、负责人、交期、备注等，点击「保存修改」。

操作记录（状态流转审计）：

- 接口：`GET /api/v1/work-orders/{id}/events`，需携带版师或管理员的 Bearer 令牌。
- 页面入口：在工单列表点击「预览」打开工单预览抽屉，向下查看 **AUDIT / 操作记录** 时间线；也可点击「刷新记录」手动刷新。
- 时间线按最新在前展示每条记录的**时间、操作人、动作、状态变化与说明**，其中状态标签复用 `workOrderMeta.js` 中的中文标签。动作包括「创建工单」「编辑工单」「状态流转」。
- 刷新时机：打开预览抽屉、创建并下发工单、编辑保存、状态流转后自动刷新。加载失败时仅在时间线区域提示并可点击「重试」，不会阻断工单查看、编辑、状态流转或 PDF 导出。
- 旧工单没有历史事件时显示空状态「暂无操作记录」，后续操作仍会正常留痕。

审计记录规则：

| 操作 | 事件 `action` | 状态字段 | `detail` 说明 |
| --- | --- | --- | --- |
| 创建工单 | `created` | `from_status` 为空，`to_status` 为初始状态（默认 `pending` 待生产） | 创建工单 |
| 编辑基础信息 | `updated` | 均为空（编辑接口不修改状态） | 列出本次实际变化的字段，如 `title（款式 / 工单标题）`、`quantity（生产数量）`；支持解除关联的 `project_id` / `bom_id` / `due_date` 传 `null` 也会被记录 |
| 状态变更 | `status_changed` | `from_status` 为变更前状态，`to_status` 为变更后状态 | 如状态由「待生产」变更为「生产中」 |

- 操作人取当前登录用户，`operator_name` 优先记录 `display_name`，为空时回退 `username`；姓名以快照保存，后续改名不影响历史记录。
- 编辑时没有任何字段实际变化（空请求或原样提交）不写入 `updated` 事件；状态更新为当前相同状态时仍按原行为返回 200，但不写入 `status_changed` 事件。
- 事件仅追加、不在工单响应中暴露；现有工单字段、列表 / 详情 / 状态响应结构与工单 PDF 导出保持不变。新表 `work_order_events` 由启动时的 `Base.metadata.create_all` 自动创建，不改动已有表字段，事件随工单 ORM 级联删除。

### 5.8 导出文件

| 文件 | 入口 | 说明 |
| --- | --- | --- |
| 工单 PDF | 工单预览 →「导出工单 PDF」 | 后端 ReportLab 生成，含工单信息与关联 BOM |
| 工艺 PDF | 工单预览 →「导出工艺 PDF」 | 后端 `GET /api/v1/work-orders/{id}/process-pdf` 直接返回 PDF 并由浏览器下载，不依赖打印窗口 |
| BOM CSV | BOM 页面 →「导出 CSV」 | 后端生成，含核算摘要、面料 / 辅料明细、裁片明细，UTF-8 带 BOM |

工艺 PDF 内容（后端生成，A4）：

- 工单信息：工单号、款式、状态、优先级、数量、车间、负责人、交货日期、创建时间、状态更新时间、关联项目 / BOM
- 工艺解析摘要：裁片 / 车线 / 冲孔数量，以及识别文字说明
- 裁片明细表：裁片、物料、面积 mm² / m²、周长 mm；项目无工艺解析时回退到 BOM 裁片，并提示「未获取到项目工艺解析结果」
- 物料清单：类别、名称、规格、用量 + 单位、金额、备注，附面积与预估金额摘要；未关联 BOM 时给出说明
- 生产说明、制单人 / 审核 / 车间签收栏与生成时间

工艺 PDF 的数据容错：

- 未关联项目或 BOM 时仍正常生成，页面以文字说明代替对应区块，不会返回 500。
- `Project.craft_result`、`BomRecord.pieces_json` 按 JSON 文本解析，空值或非法 JSON 一律按空工艺处理。
- 长表格使用重复表头自动分页，中文使用与工单 PDF 相同的中文字体探测与回退策略。

### 5.9 角色边界验证

- 设计师：可生成、解析、管理项目、使用素材库；看不到 BOM / ORDERS 导航；直接访问 `/bom` 或 `/work-orders` 会进入 403 无权限页（并展示被拒绝路径），未知路径显示 404 页。
- 工厂版师：可使用素材库、BOM、车间工单；看不到 PROJECTS 导航；BOM 只能上传解析，工单表单不显示关联项目。
- 管理员：全部功能可用。

### 5.10 常见测试检查点

- 新建项目后项目列表数量增加。
- 生成鞋面后 `static/generated/` 出现新图片。
- 工艺解析后 `static/analyzed/` 出现标注图，右侧统计与风险正常。
- 2D 画布可框选、标记、局部重绘，版本可保存与载入。
- 工作台可切换到 3D 预览，拖动旋转 / 缩放模型并切换鞋款与配色。
- BOM 结果包含面料 / 辅料行，CSV 可下载并打开。
- 工单创建后可编辑、状态可流转，工单 PDF 可下载。
- 工艺 PDF 直接由后端下载，内容包含工单信息、工艺解析与物料清单两个区块。
- 控制台无 JS 报错。

---

## 6. 版本局限与后续迭代方向

### 6.1 当前局限

| 领域 | 当前实现 | 局限 |
| --- | --- | --- |
| 鞋面生成 | 默认占位，可通过 `IMAGE_PROVIDER` 切换硅基流动真实模型 | 真实模型效果依赖提示词与参考素材，尚未做鞋类 LoRA 微调 |
| 图生图 / 局部重绘 | 裁剪选区 + 图生图 + 叠加 | 无 mask 接口，局部融合为简化实现 |
| 工艺解析 | Canny / 轮廓 / 霍夫变换模拟 | 非训练模型，复杂图片精度有限 |
| BOM | 面积 × 损耗 × 门幅利用率 + 经验辅料；CSV 由服务端导出；历史记录支持删除 | 无真实物料库、排料、多层/多料核算 |
| 工单 / 工艺 PDF | 后端 ReportLab 生成工单 PDF 与工艺 PDF，均由下载接口返回 | 工艺 PDF 暂不嵌入工艺解析标注图，模板字段固定 |
| 素材标签 | 颜色 / 背景 / 纹理 / 构图规则 | 非图像分类模型，标签粒度有限 |
| 数据存储 | SQLite + `create_all` | 无迁移工具，不适合高并发多 worker |
| 权限 | 三角色模块级权限 | 无按用户 / 部门的数据隔离、无细粒度权限 |
| 认证 | localStorage JWT，默认开发密钥 | 无刷新令牌 / 吊销 / 找回密码，需 HTTPS 与密钥管理 |
| 前端工程 | Element Plus 按需引入、路由懒加载、vendor 分包；Vitest + jsdom 单元测试 | 已移除全局全量注册与全量样式，入口与样式体积显著下降；已接入工单与权限纯逻辑单元测试，尚未接入 E2E 自动化 |
| 前端体验 | 403 / 404 路由兜底与全局错误边界（`ErrorBoundary`） | 错误页仅提供基础恢复入口，仍缺少端到端自动化测试 |
| 3D 预览 | Three.js + GLTFLoader + OrbitControls；内置 3 款 GLB 鞋款，经典板鞋含 3 个材质变体 | 模型为独立展示素材，尚未与 2D 生成结果、裁片或用户上传的 GLB 联动 |
| 工程化 | 无自动化测试 / CI / 监控 | 目前为本地联调与手工验证 |

前端构建优化效果（已完成）：

| 指标 | 优化前 | 优化后 | 变化 |
| --- | --- | --- | --- |
| 主入口 JS `index-*.js` | 1,045.43 kB（gzip 347.13 kB） | 6.62 kB（gzip 2.86 kB） | raw -99.4%，gzip -99.2% |
| 入口静态依赖 JS 合计（index + vue-vendor + element-plus + vendor） | 1,045.43 kB（gzip 347.13 kB） | 612.29 kB（gzip 207.57 kB） | gzip -40.2% |
| 入口静态依赖 CSS 合计 | 346.87 kB（gzip 48.40 kB） | 149.54 kB（gzip 22.45 kB） | gzip -53.6% |
| 入口静态依赖 JS + CSS（gzip） | 395.53 kB | 230.01 kB | -41.9% |
| 最大构建产物（Element Plus 优化后、引入 3D 前） | 1,045.43 kB（触发 500 kB 警告） | 327.85 kB（element-plus chunk，无警告） | — |

> 优化手段：`unplugin-auto-import` + `unplugin-vue-components`（`ElementPlusResolver`）按需引入组件与 API 并注入样式；`App.vue` 通过 `<el-config-provider :locale="zhCn">` 保留中文语言包；`LoginView` 改为动态 `import()`；`manualChunks` 拆分 `vue-vendor` / `element-plus` / `vendor` / `three`。首页额外按需加载 `HomeView` 分包约 6.29 kB（gzip）。

引入 3D 预览后新增 `ModelViewer` 独立分包（约 9.9 kB）与 `three` 懒加载 chunk（约 661 kB / gzip 166 kB）；`ModelViewer` 仅在首次点击「3D 预览」时通过 `defineAsyncComponent` 请求，主入口 JS 仍约 6.6 kB。该 chunk 属于已知的按需加载 3D 引擎，`vite.config.js` 将其体积提示阈值单独放宽至 700 kB。

其他说明：

- 公开注册仅开放设计师 / 工厂版师；管理员由首个注册账号自动获得，或由现有管理员创建。
- 素材库的删除接口已存在，但前端暂未提供删除入口；BOM 历史记录已提供前端删除入口。
- 工艺 PDF 与工单 PDF 均由后端直接返回，不再依赖浏览器打印窗口；工艺 PDF 暂不嵌入工艺解析标注图。
- 文件上传限制 15MB，静态资源公开访问。

### 6.2 后续迭代方向

1. **AI 能力**
   - 已接入硅基流动 T2I / 指令编辑；待补 ControlNet 结构控制与真正的 mask 局部重绘。
   - 裁片分割、车线 / 冲孔检测替换为训练模型，返回置信度与人工修正。
   - 素材标签使用多标签图像分类模型。

2. **设计与开版**
   - 照片转工程线稿：单只鞋裁切、两步线稿化、纯黑白后处理。
   - 线稿矢量化：SVG / DXF 导出，裁片闭合、单位换算与版师可编辑。
   - 裁片展开、缝份、刀口与纸样标注。

3. **BOM 与制造**
   - 真实物料库、价格库、多层面料、辅料单耗规则。
   - 自动排料 / 套裁、门幅组合、损耗按工艺细分。
   - 服务端生成 Excel / PDF，BOM 版本与审批。

4. **工单与车间**
   - 工艺 PDF 模板版本化 / 多语言、二维码 / 条码、嵌入工艺标注图。
   - 排产、工位、进度上报、完工统计；在现有创建 / 编辑 / 状态流转审计日志基础上，继续补充筛选、导出与更细粒度的操作追踪。
   - 消息通知、移动端车间扫码、工单撤回 / 作废。

5. **平台与安全**
   - PostgreSQL + Alembic 迁移、Redis、对象存储、Docker Compose、Nginx、CI/CD。
   - 细粒度 RBAC、部门 / 用户数据隔离、刷新令牌、密码找回、操作审计。
   - 限流、上传病毒扫描、HTTPS、密钥托管、监控与日志。

6. **前端体验**
   - 已完成 Element Plus 按需引入、路由级代码分割与 vendor 分包；后续继续补充构建体积预算与 CI 体积检查。
   - 工作台自动保存草稿、离线恢复、快捷键、移动端适配。
   - 将 3D 鞋款与 2D 鞋面 / 裁片数据联动，支持上传自定义 GLB、材质与配色编辑。
   - 国际化、可访问性与端到端自动化测试（已接入 Vitest 单元测试、403 / 404 路由兜底与全局错误边界；后续补充组件测试与 E2E）。

---

## 7. 模型与系统替换点

- 文生 / 图生图像模型：`app/services/image_model.py`
  - `generate_upper_from_text`、`generate_upper_from_image`
- 工艺识别模型：`app/services/craft_analysis.py`
  - `_detect_pieces`、`_detect_stitch_lines`、`_detect_holes`
- 素材标签模型：`app/services/material_tags.py`
  - `generate_tags`
- BOM 估算：`app/services/bom_calc.py`
  - `calculate_bom`

保持这些函数返回的数据结构不变，即可在不改动路由和前端协议的情况下替换真实模型 / 排料系统 / 物料库。

### 7.1 接入真实图像模型（火山方舟 / 硅基流动 + DeepSeek）

不配置也能启动，但只会返回占位图。选一个图像 provider 填进 `.env`：

**A. 火山方舟（推荐，Seedream 4.0 有免费额度）**

- 控制台 / 实名认证：<https://console.volcengine.com/ark/region:cn-beijing/overview>
- 开通模型：<https://ark.volcengine.com/region:cn-beijing/openManagement>（视觉大模型 → Doubao-Seedream-4.0 → 开通服务）
- 创建 API Key：<https://ark.volcengine.com/region:cn-beijing/apiKey>（注意是 API Key，不是 AK/SK）

```bash
IMAGE_PROVIDER=volcengine
ARK_API_KEY=你的方舟 API Key
ARK_IMAGE_MODEL=doubao-seedream-4-0-20260415
ARK_IMAGE_SIZE=2K
ARK_WATERMARK=0
```

**B. 硅基流动（Kolors 免费）**

- API Key：<https://cloud.siliconflow.cn/account/ak>

```bash
IMAGE_PROVIDER=siliconflow
SILICONFLOW_API_KEY=你的硅基流动 Key
```

DeepSeek（可选，用于结构化提示词）：<https://platform.deepseek.com/api_keys>

模型对照：

| provider | 用途 | 模型 ID | 说明 |
| --- | --- | --- | --- |
| 火山方舟 | 文生图 / 图生图 | `doubao-seedream-4-0-20260415` | 4.0，通常 200 张免费额度，2K |
| 火山方舟 | 更高质量 | `doubao-seedream-5-5-261028` | 5.5，约 0.13 元/张起（2K 内） |
| 硅基流动 | 文生图 | `Kwai-Kolors/Kolors` | 免费，适合打通链路与试提示词 |
| 硅基流动 | 文生图（更好） | `Qwen/Qwen-Image` | 中文理解更好，约 0.3 元/张 |
| 硅基流动 | 图生图 / 指令编辑 | `Qwen/Qwen-Image-Edit-2509` | 改高帮、加冲孔、换材质 |

**自检**（在项目根目录、激活虚拟环境后）：

```bash
python scripts/check_image_provider.py          # 真实调用
python scripts/check_image_provider.py --mock   # 不联网，只验证链路
```

**接口变化**：
   - `POST /api/v1/generate/text` 新增 `count`（1–4）与 `output_mode`（`lineart` / `concept` / `auto`）。
   - `POST /api/v1/generate/text` 请求体与 `POST /api/v1/generate/image` 表单新增可选 `negative_prompt`（最长 500 字符）；留空时使用模板自动生成的负向提示词，非空时覆盖模板值。
   - 响应新增 `images`、`prompt_used`、`negative_prompt`、`provider`、`model`、`fallback`。

**实现细节**：火山方舟用 `response_format=b64_json` 直接取图；硅基流动的 URL 只有 1 小时有效期，后端会立即转存到 `static/generated/`。`lineart` 模式默认做纯黑白净化（`IMAGE_CLEAN_LINE_ART=1`），避免灰底和抗锯齿灰边影响后续工艺解析。

### 7.2 3D 模型素材

工作台 3D 预览使用的模型位于 `frontend/public/models/`：

- `shoe-variants.glb`：Materials Variants Shoe（Shopify，CC BY 4.0），含 `midnight` / `beach` / `street` 三个材质变体；
- `trainer.glb`：Trainer（jeremy / Poly Pizza，CC BY 3.0）；
- `boots.glb`：Boots（Isa Lousberg / Poly Pizza，CC0）。

完整来源与许可说明见 [`frontend/public/models/LICENSES.md`](frontend/public/models/LICENSES.md)。模型由 `GLTFLoader` 加载，`OrbitControls` 提供 360° 旋转 / 缩放；新增模型时在 `frontend/src/data/shoeModels.js` 中注册即可。

---

## 鞋面草图提示词库

文生鞋面使用的 2D 展开裁片工程线稿提示词库：

- 人读版：[`docs/shoe-upper-prompt-library.md`](docs/shoe-upper-prompt-library.md)
- 结构化版：[`docs/shoe-upper-prompts.json`](docs/shoe-upper-prompts.json)

包含统一正向 / 反向基底、板鞋 / 老爹鞋 / 马丁靴 / 网面运动鞋的品类补充，
以及 15 条用户示例描述。默认要求白底、纯黑干净线稿、裁片分离平铺、无 3D/阴影/文字。

> 负向提示词由 `app/services/llm_prompt.py` 的模板自动生成，也可在请求中通过可选的
> `negative_prompt` 自定义覆盖；留空时使用模板默认值，最终生效值通过响应里的
> `negative_prompt` 返回。

---

## 8. 完成情况

前端与后端功能已全部打通：

- Liquid Glass 首页大屏（轮播、浮动玻璃导航、底部分段胶囊、实色设计空间卡片）
- 登录、注册与三角色权限
- 项目列表与设计师工作台（2D 画布）
- 设计师工作台 360° 3D 鞋款预览（经典板鞋 / 轻量训练鞋 / 工装短靴，支持自动旋转、重置视角与配色切换）
- 文生 / 图生鞋面、局部重绘、标记与版本
- 工艺解析与风险提示
- 素材库上传、检索、标签、参考图引用
- BOM 物料核算与 CSV 导出
- 车间工单创建、编辑、下发、状态流转、工单 PDF 与工艺 PDF

后续可在现有接口与数据结构基础上逐步替换为真实 AI、真实开版数据与生产级业务系统。
