import os
from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

# 导入你刚才写的模块
from core.agent import NewsAgent
from tools.news_tool import search_latest_news, news_tool_schema

load_dotenv()


# 初始化 FastAPI
app = FastAPI(title="News Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 Agent (全局实例)
agent = NewsAgent(
    api_key=os.getenv("DEEPSEEK_KEY"),
    base_url=os.getenv("BASE_URL"),
    model_name=os.getenv("MODEL_NAME"),
    system_prompt="你是一个专业的新闻聚合助理。你可以调用工具获取最新资讯，并用客观、清晰的语言总结给用户。"
)
agent.register_tool(news_tool_schema, search_latest_news)

# 定义前端传过来的数据格式
class ChatRequest(BaseModel):
    message: str

# 暴露一个 POST 接口供前端调用
@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    try:
        # 调用 agent 生成回复
        reply = agent.chat(request.message)
        return {"status": "success", "reply": reply}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# 如果你想直接运行这个文件
if __name__ == "__main__":
    import uvicorn
    # 启动服务器，运行在 8000 端口
    uvicorn.run(app, host="0.0.0.0", port=8000)