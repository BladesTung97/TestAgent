FROM python:3.11-slim

WORKDIR /app

# 1. 禁用 Python 缓存，确保日志实时输出（解决你看不到日志的问题）
ENV PYTHONUNBUFFERED=1
# 2. 确保代码能正确识别模块路径
ENV PYTHONPATH=/app

# 安装依赖
COPY requirements.txt .
# 注意：请确保你的 requirements.txt 中包含了 mcp[cli], uvicorn, starlette, asyncpg, pydantic
RUN pip install --no-cache-dir -r requirements.txt

# 复制源代码
COPY . .

# 设置环境变量
ENV DSN=postgresql://sparkx:123123@postgres:5432/sparkx
ENV SCHEMA=public

# 暴露 SSE 端口
EXPOSE 8000

# 核心修改：使用 python 直接运行脚本，而不是使用 mcp 包装器。
# FastMCP 脚本自带的命令行界面通常比 'mcp run' 工具支持更多的选项（如 --host）。
CMD ["python", "src/postgres/server.py", "--transport", "sse", "--host", "0.0.0.0", "--port", "8000"]