FROM python:3.11-slim

WORKDIR /app

# 安装运行所需的 Python 包
RUN pip install --no-cache-dir fastmcp requests

# 将您的脚本拷贝到容器内
COPY textin_mcp.py .

# 暴露 FastMCP 默认端口
EXPOSE 8000

# 启动服务并指定为 sse 模式
CMD ["python", "textin_mcp.py"]