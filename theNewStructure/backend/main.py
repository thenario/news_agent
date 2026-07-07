import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from src.agent.deep_dive import DeepDiveAgent

load_dotenv()

app = FastAPI(title="Pure Chat Test Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

deep_dive_agent = DeepDiveAgent()

# 定义一个纯粹的对话请求体，不要 article_id
class PureChatRequest(BaseModel):
    message: str
    history: list

@app.post("/api/chat")
def chat_test(request: PureChatRequest):
    """纯粹的流式对话测试接口"""
    try:
        # 格式化前端传来的历史记录
        formatted_history = [{"role": msg.get("role"), "content": msg.get("content")} for msg in request.history]

        # 调用 Agent（去掉文章上下文参数）
        event_generator = deep_dive_agent.chat_pure(
            user_message=request.message,
            chat_history=formatted_history
        )
#这里的流式回复实现原理，以及nginx里的相关配置原理
        return StreamingResponse(event_generator, media_type="text/event-stream")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    #uvicron是什么
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)