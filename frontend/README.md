# 鞋绘智搭 · 前端

Vue 3 + Element Plus + Three.js 前端，对接鞋绘智搭 FastAPI 后端。

> 完整项目目录、依赖清单、部署手册、测试流程与迭代方向见根目录
> [`README.md`](../README.md)。本文仅保留前端快速启动说明。

## 已实现页面

- `/` 首页大屏（Liquid Glass 浮动导航、轮播、底部分段胶囊、设计空间卡片）
- `/login` 登录页（设计师 / 工厂版师 / 管理员）
- `/register` 注册页（设计师 / 工厂版师；首个账号自动成为管理员）
- `/projects` 项目列表页（检索、分页、新建项目）
- `/projects/:id` 设计师工作台
  - 左侧：模板库、文生鞋面、参考图生成、项目版本
  - 中间：2D 画布（框选、局部重绘、拖拽标记）与 360° 3D 预览（经典板鞋 / 轻量训练鞋 / 工装短靴）
  - 右侧：工艺解析（裁片 / 车线 / 冲孔 / 风险提示）
- `/materials` 素材库（上传、自动标签、检索、作为参考图进入工作台）
- `/bom` BOM 物料核算（裁片来源、面料 / 辅料、损耗、CSV 导出）
- `/work-orders` 车间工单（预览、编辑、下发、状态流转、工单 / 工艺 PDF 后端下载）
- `/403` 无权限页（展示当前角色与被拒绝路径，提供返回首页 / 上一页 / 切换账号）
- `/404` 未找到页（展示当前路径，提供返回首页 / 上一页）；未知路径自动进入 404
- 全局错误边界（`src/components/ErrorBoundary.vue`）：捕获路由视图渲染异常并显示可恢复兜底页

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

## 测试

```bash
npm run test        # 单次运行全部单元测试
npm run test:watch  # 监听模式
```

- 测试基座：Vitest + jsdom + `@vue/test-utils`，配置见 `vitest.config.js`（沿用 `@vitejs/plugin-vue`），依赖仅位于 `devDependencies`。
- 用例组织：统一放在与源码同级的 `__tests__` 目录，文件名为 `*.spec.js`（`src/**/__tests__/*.spec.js`）。
- 当前覆盖：
  - `src/data/__tests__/workOrderMeta.spec.js`：工单状态 / 优先级元数据与选项、审计事件动作标签、未知值安全回退。
  - `src/utils/__tests__/workOrderActions.spec.js`：工单状态按钮可用条件（`src/utils/workOrderActions.js`，页面与测试共用）。
  - `src/utils/__tests__/format.spec.js`：`padId`、`formatDateTime`、`formatDecimal`、`formatFileSize` 的正常与空值输入。
  - `src/stores/__tests__/auth.spec.js`：`canUseProjects` / `canUseBom` / `canUseWorkOrders` 在三种角色下的权限结果。
- 所有测试在本地 jsdom 环境离线、确定性运行，不访问真实后端、模型服务或网络，不写入 `data/`、`static/`。

## 角色可见性

| 页面 / 功能 | 设计师 | 工厂版师 | 管理员 |
| --- | --- | --- | --- |
| 项目 / 设计工作台 | ✓ | — | ✓ |
| 素材库 | ✓ | ✓ | ✓ |
| BOM 核算 | — | ✓ | ✓ |
| 车间工单 | — | ✓ | ✓ |

工厂版师访问项目地址会进入 403 无权限页；设计师访问 BOM / 工单同样显示 403；未知路径显示 404 页面，不再自动跳回首页。

## 构建与部署

```bash
npm run build
npm run preview
```

构建产物在 `dist/`。生产部署需由 Nginx 等静态服务器托管，并将 `/api`、`/static`
反向代理到 FastAPI；history 路由需配置 `try_files $uri $uri/ /index.html;`。

## 构建优化

- Element Plus 按需引入：`unplugin-auto-import` + `unplugin-vue-components`（`ElementPlusResolver`），组件、指令（`v-loading`）与 API（`ElMessage`、`ElMessageBox`）自动导入并注入对应样式；`main.js` 不再全量注册 Element Plus 或引入 `element-plus/dist/index.css`。
- 中文语言包：`App.vue` 使用 `<el-config-provider :locale="zhCn">` 包裹路由视图，分页、日期选择器、确认框等保持中文。
- 路由懒加载：全部页面（含 `LoginView`）均通过动态 `import()` 加载。
- 分包策略：`vite.config.js` 的 `manualChunks` 将 `vue-vendor`、`element-plus`、`vendor` 拆分为独立缓存块。
- 构建效果：主入口 `index-*.js` 由 1,045.43 kB（gzip 347.13 kB）降至 6.62 kB（gzip 2.86 kB）；入口静态依赖 JS + CSS 的 gzip 总量由约 395.5 kB 降至约 230.0 kB（约 -42%）。以上为 Vite 6 生产构建实测值，具体哈希随构建变化。
- 3D 预览：`ModelViewer` 通过 `defineAsyncComponent` 懒加载，`three` 单独分包（约 661 kB / gzip 166 kB），仅首次点击「3D 预览」时请求；模型文件位于 `public/models/`，来源与许可见 `public/models/LICENSES.md`。

## 说明

- 登录令牌存储于 `localStorage`，请求自动携带 `Authorization: Bearer <token>`。
- 令牌失效（401）自动清理登录态并跳转登录页。
- 工作台自动恢复项目 `meta.last_workbench` 与最近一次工艺解析结果。
- 工作台编辑中的改动会按项目防抖写入 `localStorage` 草稿，刷新或重进项目时可选择恢复或丢弃；保存版本后会清理草稿，有未保存改动离开页面时会二次确认。
- 工作台 3D 预览内置 3 个 GLB 鞋款，支持 360° 旋转、滚轮缩放、自动旋转、视角重置与经典板鞋三配色切换；模型来源与许可见 `public/models/LICENSES.md`。
- 首页轮播图为本地示例素材（`public/images/hero-01~03.jpg`），可替换为品牌图片。
- 工单 PDF 与工艺 PDF 均由后端 ReportLab 生成，页面按钮通过 `GET /api/v1/work-orders/{id}/pdf`、`GET /api/v1/work-orders/{id}/process-pdf` 下载 Blob，不再打开浏览器打印窗口。
- 素材库的删除接口后端已具备但前端暂无入口；BOM 历史记录已支持前端删除。
- 完整部署、测试步骤与已知局限见根目录 README。
