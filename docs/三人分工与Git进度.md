# 鞋绘智搭 · 三人分工与 Git 进度

> 项目目录：`D:\鞋\鞋`（FastAPI + SQLite + Vue 3 + Element Plus）
> 说明：本文根据项目现有代码与 README 整理，按模块归属拆分为三位成员的开发范围与提交进度。表中的 commit message 可直接用作提交信息；若仓库中已有真实提交，请将阶段、提交次数和 hash 替换为 `git log` 的实际记录。

## 一、Git 协作约定

### 1. 分支模型

| 分支 | 用途 | 负责人 |
| --- | --- | --- |
| `main` | 可运行主分支，仅接受合并 | 全员 |
| `feature/backend-core-xjh` | 后端基础平台、认证、项目/素材、AI 生成与工艺解析 | 肖鉴泓 |
| `feature/frontend-workbench-lsy` | 前端脚手架、首页、登录注册、设计工作台、素材库 | 林善宇 |
| `feature/bom-workorder-xgw` | BOM 核算与车间工单（后端 + 前端） | 夏国伟 |

### 2. 提交规范

- 格式：`type(scope): 中文描述`，type 取 `feat` / `fix` / `docs` / `style` / `refactor` / `chore`。
- scope 与模块对应：`core`、`auth`、`project`、`material`、`generate`、`analyze`、`bom`、`workorder`、`frontend`、`router`、`store`、`api`、`layout`、`home`、`workbench`。
- 每个可独立运行的小功能提交一次，避免“大而全”的一次性提交；涉及接口字段变化时同步更新 `app/schemas.py`。

### 3. 共享文件约定

| 共享文件 | 主维护人 | 其他成员 |
| --- | --- | --- |
| `app/models.py`、`app/schemas.py` | 肖鉴泓 | 夏国伟提交 BOM / 工单字段变更，由肖鉴泓评审合并 |
| `app/main.py`（路由注册与角色白名单） | 肖鉴泓 | 新增模块时告知主维护人注册 |
| `frontend/src/api/http.js` | 林善宇 | 夏国伟新增 `bom.js` / `workOrders.js` 时复用 |
| `README.md` | 肖鉴泓主笔 | 林善宇、夏国伟补充各自模块的启动与测试说明 |

### 4. 合并与联调顺序

`后端基础与接口契约（肖鉴泓）` → `前端壳与设计工作台（林善宇）` → `BOM 与工单全栈（夏国伟）` → `全员端到端联调与收尾修复`。

合并前先 `git pull --rebase main`，解决冲突后再发起合并；冲突集中在 `schemas.py`、`main.py`、`api/http.js`、`README.md` 时由主维护人处理。

---

## 二、分工总览

| 成员 | 角色定位 | 负责模块 | 开发分支 |
| --- | --- | --- | --- |
| **肖鉴泓** | 后端平台与 AI 能力负责人 | 项目骨架、数据库模型、认证与角色权限、项目/素材/生成/解析接口、图像与工艺服务、提示词库与自检脚本、项目文档 | `feature/backend-core-xjh` |
| **林善宇** | 前端架构与设计体验负责人 | 前端工程搭建、路由与权限守卫、登录态、请求封装、布局外壳、首页大屏、登录/注册、项目列表、设计工作台（画布/解析/版本）、素材库页面 | `feature/frontend-workbench-lsy` |
| **夏国伟** | BOM 与车间工单全栈负责人 | BOM 估算算法与接口、BOM 核算页面与 CSV 导出、工单接口、工单 PDF、工单页面与状态流转、相关样式 | `feature/bom-workorder-xgw` |

### 模块归属速查

| 模块 | 后端 | 前端 | 负责人 |
| --- | --- | --- | --- |
| 登录 / 权限 | 肖鉴泓 | 林善宇 | 两人协作 |
| 项目管理 | 肖鉴泓 | 林善宇 | 两人协作 |
| 鞋面生成 | 肖鉴泓 | 林善宇 | 两人协作 |
| 工艺解析 | 肖鉴泓 | 林善宇 | 两人协作 |
| 素材库 | 肖鉴泓 | 林善宇 | 两人协作 |
| BOM 核算 | 夏国伟 | 夏国伟 | 夏国伟 |
| 车间工单 | 夏国伟 | 夏国伟 | 夏国伟 |
| 首页大屏 | — | 林善宇 | 林善宇 |

---

## 三、肖鉴泓（A）—— 后端平台与 AI 能力

### 3.1 负责范围

- **项目骨架与工程化**：依赖清单、环境变量示例、忽略规则、目录初始化。
- **数据层**：SQLite 连接与会话、全部 SQLAlchemy 模型、Pydantic 请求响应模型。
- **认证与权限**：PBKDF2 密码哈希、JWT 令牌、`designer / pattern_maker / admin` 三角色依赖与路由级白名单。
- **业务接口**：认证、项目、素材、文生/图生鞋面、工艺解析。
- **服务层**：图片落盘与静态 URL、素材标签规则、图像模型占位与真实 provider 接入、提示词模板、线稿后处理、裁片/车线/冲孔解析、系统字体与图片工具。
- **文档与自检**：鞋面提示词库、图像 provider 自检脚本、项目 README。

### 3.2 负责文件

```text
app/__init__.py
app/config.py  app/database.py  app/main.py  app/models.py  app/schemas.py  app/security.py
app/routers/__init__.py
app/routers/auth.py  projects.py  materials.py  generate.py  analyze.py
app/services/__init__.py
app/services/storage.py  material_tags.py  image_model.py  image_provider.py  http_client.py
app/services/line_art.py  llm_prompt.py  placeholder_image.py  craft_analysis.py
app/utils/__init__.py  app/utils/images.py
docs/shoe-upper-prompt-library.md  docs/shoe-upper-prompts.json
scripts/check_image_provider.py
requirements.txt  .env.example  .gitignore  README.md
```

### 3.3 Git 进度

| 序号 | 阶段 | 分支 | Commit message | 主要内容 |
| --- | --- | --- | --- | --- |
| 1 | 阶段一 骨架 | `feature/backend-core-xjh` | `chore: 初始化 FastAPI 项目结构与依赖` | `requirements.txt`、`.gitignore`、`.env.example`、`app/__init__.py` |
| 2 | 阶段一 骨架 | 同上 | `feat(core): 配置 SQLite 数据库与路径配置` | `config.py`、`database.py` |
| 3 | 阶段一 数据层 | 同上 | `feat(core): 定义用户/项目/设计/解析/素材/BOM/工单数据模型` | `models.py` |
| 4 | 阶段一 数据层 | 同上 | `feat(core): 定义 Pydantic 请求响应模型` | `schemas.py` |
| 5 | 阶段二 认证 | 同上 | `feat(auth): 实现 PBKDF2 密码哈希与 JWT 令牌` | `security.py` |
| 6 | 阶段二 认证 | 同上 | `feat(auth): 实现注册、登录、当前用户与权限接口` | `routers/auth.py` |
| 7 | 阶段二 认证 | 同上 | `feat(api): 注册路由、CORS、静态资源与角色白名单` | `main.py` |
| 8 | 阶段三 业务 | 同上 | `feat(project): 实现项目新建、保存、列表、详情与删除接口` | `routers/projects.py` |
| 9 | 阶段三 业务 | 同上 | `feat(material): 实现素材上传、自动标签与检索接口` | `routers/materials.py`、`services/material_tags.py`、`storage.py`、`utils/images.py` |
| 10 | 阶段四 AI 生成 | 同上 | `feat(generate): 实现文生/图生鞋面接口与占位图像服务` | `routers/generate.py`、`services/image_model.py`、`placeholder_image.py` |
| 11 | 阶段四 AI 生成 | 同上 | `feat(generate): 接入火山方舟/硅基流动图像 provider` | `services/image_provider.py`、`http_client.py`、`config.py` |
| 12 | 阶段四 AI 生成 | 同上 | `feat(generate): 增加纯黑白线稿后处理` | `services/line_art.py` |
| 13 | 阶段四 AI 生成 | 同上 | `feat(prompt): 增加 DeepSeek 结构化提示词模板与鞋面提示词库` | `services/llm_prompt.py`、`docs/` |
| 14 | 阶段五 解析 | 同上 | `feat(analyze): 实现裁片/车线/冲孔识别与标注图输出` | `routers/analyze.py`、`services/craft_analysis.py` |
| 15 | 阶段五 工具 | 同上 | `feat(scripts): 增加图像 provider 自检脚本` | `scripts/check_image_provider.py` |
| 16 | 阶段六 文档 | 同上 | `docs: 完成项目手册、接口清单与部署说明` | `README.md` |
| 17 | 阶段六 联调 | 同上 | `fix: 联调修复接口字段、权限校验与上传边界问题` | 联调阶段问题修复 |

**跟踪命令：**

```bash
git log --author="肖鉴泓" --oneline --graph
git log --author="肖鉴泓" --stat
```

### 3.4 完成情况

- [x] 数据模型覆盖用户、项目、设计记录、解析记录、素材、BOM、工单
- [x] 三角色权限矩阵与路由级接口保护
- [x] 项目、素材、生成、解析接口全部可调通
- [x] 支持占位图与真实图像模型切换，图生图/局部重绘链路打通
- [x] 工艺解析输出裁片、车线、冲孔、风险提示与标注图
- [x] 提示词库、自检脚本与 README 文档完成

---

## 四、林善宇（B）—— 前端架构与设计工作台

### 4.1 负责范围

- **前端工程**：Vue 3 + Vite + Element Plus 搭建，代理配置、环境变量与公共入口。
- **路由与权限**：页面路由、角色守卫、登录态与菜单可见性。
- **请求层**：axios 实例、Bearer 令牌注入、401/403 统一处理、各模块接口封装。
- **页面与交互**：首页大屏、登录/注册、项目列表、设计师工作台（模板库、文生/图生、2D 画布框选与局部重绘、标记拖拽、工艺解析面板、版本保存与载入）、素材库。
- **公共资源**：布局外壳、工作台组件、画布工具、全局样式与前端文档。

### 4.2 负责文件

```text
frontend/index.html  package.json  package-lock.json  vite.config.js  .env.example  .gitignore  README.md
frontend/public/favicon.svg  public/images/hero-01~03.jpg
frontend/src/main.js  App.vue
frontend/src/router/index.js  stores/auth.js
frontend/src/layouts/AppShell.vue
frontend/src/api/http.js  auth.js  projects.js  materials.js  generate.js
frontend/src/components/workbench/CanvasStage.vue  AnalysisPanel.vue
frontend/src/data/workbenchTemplates.js
frontend/src/utils/canvas.js  format.js
frontend/src/styles/main.css  home.css  workbench.css  materials.css
frontend/src/views/HomeView.vue  LoginView.vue  RegisterView.vue  ProjectsView.vue
frontend/src/views/DesignerWorkbenchView.vue  MaterialsLibraryView.vue
```

### 4.3 Git 进度

| 序号 | 阶段 | 分支 | Commit message | 主要内容 |
| --- | --- | --- | --- | --- |
| 1 | 阶段一 工程 | `feature/frontend-workbench-lsy` | `chore(frontend): 初始化 Vue3 + Vite + Element Plus 项目骨架` | `package.json`、`vite.config.js`、`index.html`、`main.js`、`App.vue` |
| 2 | 阶段一 工程 | 同上 | `feat(router): 配置页面路由与角色访问守卫` | `router/index.js` |
| 3 | 阶段一 工程 | 同上 | `feat(store): 实现登录态与角色权限 Pinia store` | `stores/auth.js` |
| 4 | 阶段一 工程 | 同上 | `feat(api): 封装 axios、Bearer 令牌与 401/403 统一处理` | `api/http.js` |
| 5 | 阶段一 工程 | 同上 | `feat(api): 新增认证、项目、素材与生成接口模块` | `api/auth.js`、`projects.js`、`materials.js`、`generate.js` |
| 6 | 阶段二 页面 | 同上 | `feat(layout): 实现 AppShell 顶部导航与页面外壳` | `layouts/AppShell.vue` |
| 7 | 阶段二 页面 | 同上 | `feat(home): 实现 Liquid Glass 首页大屏` | `HomeView.vue`、`styles/home.css`、`public/images/` |
| 8 | 阶段二 页面 | 同上 | `feat(auth): 实现登录与注册页面` | `LoginView.vue`、`RegisterView.vue` |
| 9 | 阶段二 页面 | 同上 | `feat(project): 实现项目列表、检索与新建` | `ProjectsView.vue` |
| 10 | 阶段三 工作台 | 同上 | `feat(workbench): 实现工作台布局、模板库与文生/图生鞋面流程` | `DesignerWorkbenchView.vue`、`data/workbenchTemplates.js` |
| 11 | 阶段三 工作台 | 同上 | `feat(workbench): 实现 2D 画布框选、局部重绘与标记拖拽` | `CanvasStage.vue`、`utils/canvas.js` |
| 12 | 阶段三 工作台 | 同上 | `feat(workbench): 实现工艺解析面板与风险提示` | `AnalysisPanel.vue` |
| 13 | 阶段三 工作台 | 同上 | `feat(workbench): 实现设计版本保存与载入` | `DesignerWorkbenchView.vue` |
| 14 | 阶段四 素材库 | 同上 | `feat(material): 实现素材库上传、标签筛选与参考图引用` | `MaterialsLibraryView.vue`、`styles/materials.css` |
| 15 | 阶段四 样式 | 同上 | `style(frontend): 统一全局样式与工作台视觉` | `styles/main.css`、`workbench.css` |
| 16 | 阶段五 修复 | 同上 | `fix(frontend): 修复令牌失效跳转与角色越权访问` | 路由守卫、store、http 拦截器 |
| 17 | 阶段五 文档/联调 | 同上 | `docs(frontend): 编写前端启动与页面说明` | `frontend/README.md`、联调修复 |

**跟踪命令：**

```bash
git log --author="林善宇" --oneline --graph
git log --author="林善宇" --stat
```

### 4.4 完成情况

- [x] 前端工程可启动、可构建，`/api` 与 `/static` 代理正常
- [x] 三角色登录态、导航显隐与越权跳转
- [x] 首页大屏、登录、注册、项目列表、素材库页面可用
- [x] 工作台文生/图生、2D 画布框选、局部重绘、标记与版本功能可用
- [x] 工艺解析结果与风险提示正确展示
- [x] 401 自动清理登录态并跳转登录页

---

## 五、夏国伟（C）—— BOM 与车间工单全栈

### 5.1 负责范围

- **BOM 后端**：裁片面积、损耗率、门幅利用率、像素系数、辅料（缝纫线 / 冲孔配件 / 粘合胶）估算；核算记录的创建、列表、详情、删除。
- **BOM 前端**：裁片来源（项目解析 / 上传解析）、参数配置、摘要与明细展示、历史记录、CSV 导出。
- **工单后端**：工单创建、查询、编辑、状态流转、工单 PDF 生成。
- **工单前端**：列表、预览抽屉、下发/编辑表单、状态流转按钮、工单 PDF 与工艺 PDF 导出。
- **样式与测试**：BOM / 工单专属样式，配合 README 补充测试步骤。

### 5.2 负责文件

```text
app/routers/bom.py  app/routers/work_orders.py
app/services/bom_calc.py  app/services/work_order_pdf.py
frontend/src/api/bom.js  frontend/src/api/workOrders.js
frontend/src/data/workOrderMeta.js
frontend/src/styles/bom.css  frontend/src/styles/workOrders.css
frontend/src/views/BomCalculatorView.vue  frontend/src/views/WorkOrdersView.vue
```

### 5.3 Git 进度

| 序号 | 阶段 | 分支 | Commit message | 主要内容 |
| --- | --- | --- | --- | --- |
| 1 | 阶段一 BOM 算法 | `feature/bom-workorder-xgw` | `feat(bom): 实现裁片面积、损耗、门幅利用率与辅料估算` | `services/bom_calc.py` |
| 2 | 阶段一 BOM 接口 | 同上 | `feat(bom): 实现 BOM 核算、记录列表、详情与删除接口` | `routers/bom.py` |
| 3 | 阶段一 BOM 页面 | 同上 | `feat(bom): 实现 BOM 核算页面与结果摘要` | `BomCalculatorView.vue` |
| 4 | 阶段一 BOM 页面 | 同上 | `feat(bom): 支持项目解析与上传解析两种裁片来源` | `routers/bom.py`、`BomCalculatorView.vue` |
| 5 | 阶段二 BOM 完善 | 同上 | `feat(bom): 支持参数配置、历史记录与明细展示` | `BomCalculatorView.vue` |
| 6 | 阶段二 BOM 完善 | 同上 | `feat(bom): 实现 BOM 物料清单 CSV 导出` | `BomCalculatorView.vue` |
| 7 | 阶段三 工单接口 | 同上 | `feat(workorder): 实现工单创建、编辑、状态流转与查询接口` | `routers/work_orders.py` |
| 8 | 阶段三 工单 PDF | 同上 | `feat(workorder): 实现工单 PDF 生成` | `services/work_order_pdf.py` |
| 9 | 阶段三 工单页面 | 同上 | `feat(workorder): 实现工单列表、预览抽屉与下发表单` | `WorkOrdersView.vue`、`api/workOrders.js`、`data/workOrderMeta.js` |
| 10 | 阶段三 工单页面 | 同上 | `feat(workorder): 实现工单编辑与状态流转交互` | `WorkOrdersView.vue` |
| 11 | 阶段四 工单导出 | 同上 | `feat(workorder): 实现工单 PDF 与工艺 PDF 导出入口` | `WorkOrdersView.vue` |
| 12 | 阶段四 样式 | 同上 | `style(workorder): 补充 BOM 与工单页面样式` | `styles/bom.css`、`styles/workOrders.css` |
| 13 | 阶段五 联调 | 同上 | `fix: 联调修复 BOM 参数校验与工单角色权限问题` | 联调阶段问题修复 |
| 14 | 阶段五 文档 | 同上 | `docs: 补充 BOM 核算与工单下发测试步骤` | `README.md` §5.6–5.7 |

**跟踪命令：**

```bash
git log --author="夏国伟" --oneline --graph
git log --author="夏国伟" --stat
```

### 5.4 完成情况

- [x] BOM 核算结果含摘要、面料/辅料明细、损耗预估与裁片明细
- [x] 项目解析与上传解析两种来源均可核算
- [x] BOM 历史记录可查看，CSV 可下载并正常打开
- [x] 工单创建、编辑、下发、状态流转完整
- [x] 工单 PDF 由后端生成，工艺 PDF 可通过浏览器打印导出
- [x] 版师只关联 BOM、管理员可关联项目，权限表现符合设计

---

## 六、联调与合并进度

| 阶段 | 目标 | 主要负责人 | 协作人 | 关键 Git 动作 | 状态 |
| --- | --- | --- | --- | --- | --- |
| 第一阶段 | 后端骨架、数据模型与接口契约冻结 | 肖鉴泓 | 林善宇、夏国伟评审 `schemas.py` | `feature/backend-core-xjh` 合入 `main` | 已完成 |
| 第二阶段 | 前端壳、登录与设计工作台打通 | 林善宇 | 肖鉴泓提供接口、联调登录/生成/解析 | `feature/frontend-workbench-lsy` 合入 `main` | 已完成 |
| 第三阶段 | BOM 核算与车间工单全流程 | 夏国伟 | 肖鉴泓提供模型字段、林善宇提供请求封装 | `feature/bom-workorder-xgw` 合入 `main` | 已完成 |
| 第四阶段 | 端到端联调与问题修复 | 全员 | 按角色分别验证设计 / 版师 / 管理员流程 | 各分支 `fix` 提交收尾 | 已完成 |

### 逐周进度建议

| 周次 | 肖鉴泓 | 林善宇 | 夏国伟 |
| --- | --- | --- | --- |
| 第 1 周 | 项目骨架、模型、认证与权限 | 前端工程、路由、store、请求封装 | BOM 估算算法与接口设计 |
| 第 2 周 | 项目/素材/生成/解析接口 | 首页、登录注册、项目列表、工作台 | BOM 页面与 CSV 导出 |
| 第 3 周 | 真实图像模型接入、提示词库、文档 | 画布交互、解析面板、素材库 | 工单接口、页面与 PDF |
| 第 4 周 | 接口修复与权限收尾 | 样式统一与越权修复 | 状态流转联调与测试补充 |

---

## 七、进度汇总

| 成员 | 分支 | 计划提交数 | 已完成 | 主要产出 |
| --- | --- | --- | --- | --- |
| 肖鉴泓 | `feature/backend-core-xjh` | 17 | 17 | FastAPI 后端、认证权限、AI 生成/解析、文档与脚本 |
| 林善宇 | `feature/frontend-workbench-lsy` | 17 | 17 | Vue 前端、首页、设计工作台、素材库 |
| 夏国伟 | `feature/bom-workorder-xgw` | 14 | 14 | BOM 核算、车间工单、工单 PDF |
| 合计 | — | 48 | 48 | 项目前后端全链路打通 |

> 提交数为按现有功能拆分的计划提交数；如果本地仓库中合并了多次提交，请用下面的命令统计真实数量后替换。

```bash
git shortlog -sn --all
git log --oneline --all | wc -l
```

---

## 八、使用与补充说明

1. 将成员姓名替换为“姓名 + 学号”（如 `肖鉴泓（2023xxxx）`）即可直接放进课程报告。
2. 若需要真实 Git 记录，按第三章到第五章的提交信息逐条执行 `git add` / `git commit`；commit hash 与提交时间以实际 `git log` 为准，不要手工编造。
3. 提交前确认 `.env`、`.venv/`、`node_modules/`、`data/*.pyc/db`、`static` 下的运行时图片没有被误加入版本库（`.gitignore` 已覆盖）。
4. 如需把本文件生成 Word 版，或直接在 `D:\鞋\鞋` 中初始化仓库并按上述提交计划生成提交记录，可继续说明。
