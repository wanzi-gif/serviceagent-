# ServiceAgent Frontend

ServiceAgent Python 后端的独立 Vue 调试界面。

项目目录：

```text
./ServiceAgentFrontend
```

## 功能

- 聊天调试、健康检查、监控摘要。
- 知识库检索、文档导入、文件上传。
- Skills 查看与热加载。
- 端到端评测运行。
- 工具调用 trace 查看。
- 支持 Docker + Nginx 部署。

## 接口字段

响应按 Python 后端的 snake_case 字段解析：`conv_id`、`request_id`、`agent_type`、`primary_agent`、`routing_confidence`、`latency_ms`、`knowledge_used`。

## 后端地址

前端只请求同源的 `/api` 前缀，实际后端由部署方式决定：

| 运行方式 | `/api` 指向 | 配置入口 |
|----------|-------------|----------|
| `npm run dev` | `http://localhost:8000` | `API_PROXY_TARGET`（`vite.config.js` 代理） |
| 单容器 nginx | `http://host.docker.internal:8000` | `API_URL`（`docker/entrypoint.sh` 注入） |
| 网关 compose | `http://serviceagent-python:8000` | `docker/nginx-gateway.conf` |

运行时优先级：`window.__SERVICEAGENT_CONFIG__.apiUrl` → `VITE_API_URL` → `/api`。

## 本地运行

```bash
npm install
npm run dev
```

访问 `http://localhost:5173`。后端端口不是 8000 时：

```bash
API_PROXY_TARGET=http://localhost:8000 npm run dev
```

## 静态演示版（GitHub Pages）

不启动后端也能展示对话演示与执行记录：

```bash
npm run build:demo   # 产物输出到 dist/，使用 src/lib/demoData.js 中的预录数据
npm run preview      # 本地预览 http://localhost:4173
```

演示模式与后端模式的差异：

- 对话回答、路由理由、知识证据、工具轨迹来自预录数据，不调用模型、不写知识库；
- 顶部显示「预录演示」标记，页面可正常切换对话 / 知识库 / 评测三个视图；
- 构建产物使用相对路径（`base: './'`），可直接部署到 GitHub Pages 子路径站点。

GitHub Pages 部署：把仓库推到 GitHub 后，在仓库 Settings → Pages 选择 **GitHub Actions** 作为来源，推送 `main` 分支即可由 `.github/workflows/pages.yml` 自动构建并发布（若仓库根目录不是 `serviceagent-main`，需相应调整工作流里的 `working-directory` 与产物路径）。

## Docker 部署

```bash
docker compose up -d --build
```

前提是 `ServiceAgentFrontend` 的父目录下存在这两个目录：

```text
../ServiceAgent
./
```

访问 `http://localhost`（网关入口）或 `http://localhost:5174`（前端容器）。停止：

```bash
docker compose down
```

## 后端启动参考

Python 版默认 `http://localhost:8000`，详见 `../ServiceAgent/README.md`。
