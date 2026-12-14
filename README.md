# PR Review Assistant

一个用于 GitHub Pull Request 的 Python 后端审查助手。

## 功能

- 接收 GitHub Webhook，并验证请求签名。
- 将 PR 审查任务保存到 SQLite。
- 获取 PR 的代码差异（diff），统计改动文件和增删行数。
- 根据改动类型调用不同的审查流程：工作流、依赖或 Python 代码质量。
- 提供 MCP 工具 `get_review_task`，按任务编号查询审查任务。

## 技术栈

- Python
- FastAPI
- SQLite
- DeepSeek API
- Model Context Protocol（MCP）

## API

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/health` | 检查服务是否运行 |
| POST | `/webhook` | 接收 GitHub Webhook |
| GET | `/tasks/{task_id}` | 查询审查任务 |
| GET | `/tasks/{task_id}/diff` | 获取 PR 改动和审查提示 |
| POST | `/tasks/{task_id}/review` | 执行 AI 审查 |

## 本地运行

项目需要配置 `GITHUB_WEBHOOK_SECRET` 和 `DEEPSEEK_API_KEY` 环境变量。

## 本地启动

在项目根目录打开 PowerShell，依次运行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:GITHUB_WEBHOOK_SECRET = "替换为你自己的随机字符串"
$env:DEEPSEEK_API_KEY = "替换为你自己的 DeepSeek API Key"
uvicorn app.main:app --reload
```

服务启动后，可以在浏览器打开 `http://127.0.0.1:8000/docs` 查看和试用 API。

不要把真实密钥写进 README，也不要提交到 GitHub。

## MCP 工具

MCP 服务提供 `get_review_task` 工具，可按任务编号查询审查任务。在项目根目录的 PowerShell 中运行：

```powershell
mcp run app/mcp_server.py
```

运行后终端会保持占用，这是 MCP 服务正在等待客户端连接。
