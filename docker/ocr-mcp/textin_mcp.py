from fastmcp import FastMCP
import requests
import base64

# 初始化 MCP Server
mcp = FastMCP("TextIn-OCR")

# TextIn 配置（从合合信息开发者平台获取）
APP_ID = "293d2046f4b4c66ebed8b4dc357beb8c"
APP_SECRET = "bc8bdc55985067bd2d5aab0d45224eae"

@mcp.tool()
def textin_ocr_image(image_base64: str) -> str:
    """
    使用 TextIn OCR 识别图片中的中文及手写文字
    :param image_base64: 图片的 Base64 编码字符串
    """
    url = "https://api.textin.com/ai/service/v2/recognize" # 通用文字识别接口
    headers = {
        "x-ti-app-id": APP_ID,
        "x-ti-secret-code": APP_SECRET
    }
    
    try:
        # 解码并发送请求
        image_data = base64.b64decode(image_base64)
        response = requests.post(url, data=image_data, headers=headers)
        result = response.json()
        
        if result.get("code") == 200:
            # 提取识别出的文本并按行合并
            lines = [item["text"] for item in result["result"]["lines"]]
            return "\n".join(lines)
        else:
            return f"OCR 识别失败: {result.get('message')}"
    except Exception as e:
        return f"发生错误: {str(e)}"

if __name__ == "__main__":
    # 显式指定 host="0.0.0.0"，允许外部访问
    mcp.run(transport="sse", host="0.0.0.0", port=8000)
