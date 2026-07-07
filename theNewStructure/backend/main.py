import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from schemas import ChatRequest
from src.agent.graph import build_graph
from src.agent.deep_dive import DeepDiveAgent
from src.models import AgentState

# 加载环境变量
load_dotenv()

app = FastAPI(title="A10 News API Server")

# 允许跨域（本地开发必须配置）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 实例化全局服务
deep_dive_agent = DeepDiveAgent()

# 简易内存缓存，用于存储新闻列表，方便追问时提取原文内容。
# （生产环境中，新闻列表通常会持久化到 MySQL/MongoDB/Redis 中）
ARTICLE_CACHE = {}


@app.get("/api/articles")
def get_articles():
    """触发 LangGraph 抓取/处理新闻列表"""
    try:
        graph = build_graph()
        initial: AgentState = {
            "articles": [],
            "user_profile": {"user_id": "demo", "interest_embedding": [], "history": [], "feedback": {}},
            "query": None,
            "deep_dive_context": None,
        }
        
        # 运行图
        result = graph.invoke(initial)
        articles = result.get("articles", [])
        
        # 更新缓存
        for art in articles:
            ARTICLE_CACHE[art["id"]] = art

        return {"code": 200, "message": "success", "data": articles}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
def chat_with_article(request: ChatRequest):
    """针对具体新闻进行深挖追问"""
    try:
        # 1. 查找文章原文作为上下文
        target_article = ARTICLE_CACHE.get(request.article_id)
        if not target_article:
            return {"code": 404, "message": "文章已过期，请刷新列表"}
            
        context_str = f"标题：{target_article['title']}\n内容：{target_article['content']}"

        # 2. 转换历史记录格式
        formatted_history = [
            {"role": msg.role, "content": msg.content} 
            for msg in request.history
        ]

        # 3. 调用改版后的 DeepDiveAgent
        reply = deep_dive_agent.chat(
            user_message=request.message,
            chat_history=formatted_history,
            article_context=context_str
        )

        return {
            "code": 200,
            "message": "success",
            "data": {"reply": reply}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # 在开发阶段直接运行这个文件即可启动服务
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)