# 后端自动化测试

测试基于 FastAPI `TestClient`，覆盖健康检查、认证、三角色权限矩阵与鞋面生成接口。

## 安装依赖

在项目根目录执行：

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

## 运行

```bash
pytest -q
```

说明：

- 测试会强制使用 `IMAGE_PROVIDER=mock`、`LLM_PROMPT_ENABLED=0` 并清空模型 API Key，不会访问外部网络；
- 通过 `SHOE_DATABASE_URL` 指向临时 SQLite 文件，测试结束自动清理，不写入 `data/`；
- 生成类用例会把静态文件输出重定向到 pytest 临时目录，不写入项目 `static/`；
- 每个用例执行前都会重建测试库，可重复运行。
