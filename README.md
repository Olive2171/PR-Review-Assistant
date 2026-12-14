# PR Review Assistant

一个基于 FastAPI 的 GitHub Pull Request（PR）审查助手。它通过 GitHub Webhook 接收 PR 事件，获取代码差异，结合确定性规则和 DeepSeek 生成审查结果，并在网页中展示。

## 在线演示

- **网页：** https://pr-review-assistant-kmd3.onrender.com
- **健康检查：** https://pr-review-assistant-kmd3.onrender.com/health
- **API 文档：** https://pr-review-assistant-kmd3.onrender.com/docs

### 演示步骤

1. 在已配置 Webhook 的 GitHub 仓库中打开一个新的 PR。
2. 在 GitHub 仓库的 **Settings → Webhooks → Recent Deliveries** 中打开对应的 `pull_request` 投递记录。
3. 从响应正文中找到任务编号 `id`。
4. 在演示网页输入任务编号，开始审查；也可以查看已保存的结果。

## 功能

- 验证 GitHub Webhook 的 HMAC 签名，并忽略非 PR 事件（例如首次配置 Webhook 时的 `ping`）。
- 使用 GitHub Delivery ID 避免重复创建同一投递任务。
- 将任务、状态和审查结果保存到 SQLite。
- 获取 PR diff，列出改动文件并统计新增、删除行数。
- 对 GitHub Actions 工作流和依赖文件执行确定性提醒。
- 使用 DeepSeek 分别审查工作流、依赖和 Python 代码改动。
- 提供网页启动审查、查询任务和查看保存结果。
- 提供 MCP 工具 `get_review_task`，按任务编号查询任务。

## 技术栈

- Python、FastAPI、Uvicorn
- SQLite
- GitHub Webhooks 与 REST API
- DeepSeek API（通过 OpenAI Python SDK 调用）
- Model Context Protocol（MCP）
- Render

## 审查流程

```text
GitHub PR 事件
      ↓
验证 Webhook 签名并创建任务
      ↓
SQLite 保存任务
      ↓
获取 PR diff 并运行规则检查
      ↓
DeepSeek 分析相关改动
      ↓
保存并在网页显示审查结果
```

## API

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/` | 打开审查页面 |
| GET | `/health` | 检查服务状态 |
| POST | `/webhook` | 接收 GitHub Webhook |
| GET | `/tasks/{task_id}` | 查询任务和已保存结果 |
| GET | `/tasks/{task_id}/diff` | 获取 PR 改动、统计和规则提醒 |
| POST | `/tasks/{task_id}/review` | 执行并保存 AI 审查 |

## 本地运行

### 1. 安装依赖

在项目根目录打开 PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. 设置环境变量

```powershell
$env:GITHUB_WEBHOOK_SECRET = "替换为你设置的 Webhook 密钥"
$env:GITHUB_TOKEN = "替换为有公开仓库 Pull requests 只读权限的 GitHub Token"
$env:DEEPSEEK_API_KEY = "替换为你自己的 DeepSeek API Key"
```

不要把真实密钥写进代码、README 或提交到 GitHub。`.gitignore` 已忽略 `.env` 和 SQLite 数据库文件。

### 3. 启动服务

```powershell
uvicorn app.main:app --reload
```

打开 `http://127.0.0.1:8000` 使用网页，或访问 `http://127.0.0.1:8000/docs` 查看 API 文档。

### 4. 配置 GitHub Webhook

在 GitHub 仓库的 **Settings → Webhooks → Add webhook** 中设置：

- **Payload URL：** 本地测试时需使用可从公网访问的 HTTPS 地址，部署后使用 `https://pr-review-assistant-kmd3.onrender.com/webhook`
- **Content type：** `application/json`
- **Secret：** 与 `GITHUB_WEBHOOK_SECRET` 完全相同
- **Events：** 仅选择 **Pull requests**
- 保持 **SSL verification** 开启

Webhook 密钥用于验证事件来源。部署后，请在托管平台的环境变量设置中保存密钥，不要放进仓库。

## MCP 工具

在项目根目录的 PowerShell 中运行：

```powershell
mcp run app/mcp_server.py
```

服务器提供 `get_review_task` 工具，输入 `task_id` 后返回对应任务。运行命令的终端保持打开时，MCP 服务才会运行。

## 部署说明与限制

演示站部署在 Render 免费 Web Service。免费实例空闲后会休眠，下一次访问可能需要等待唤醒；免费实例使用临时文件系统，因此 SQLite 数据可能在休眠、重启或重新部署后丢失。演示环境不保证任务记录长期保存。

AI 审查结果是辅助信息，不能替代人工代码审查。审查范围仅包括 PR diff 中可见的改动。

## 简历项目描述

基于 FastAPI、SQLite 和 DeepSeek API 构建并部署 GitHub PR 审查助手，实现 Webhook 签名验证、PR diff 获取、工作流与依赖规则检查、AI 审查及结果展示，并提供 MCP 查询工具。
