import json

def search_latest_news(keyword: str, count: int = 5):
    print(f"[执行中]:  正在搜索 {keyword} 相关讯息")
    # 这里未来可以替换成真正的爬虫或搜索引擎API调用
    return json.dumps([
        {"title": f"{keyword} 发布最新大模型", "source": "科技日报"},
        {"title": f"{keyword} 宣布开源新项目", "source": "机器之心"}
    ], ensure_ascii=False)

# 工具的说明书
news_tool_schema = {
    "type": "function",
    "function": {
        "name": "search_latest_news",
        "description": "搜索特定关键词的最新新闻资讯",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "要搜索的关键词或主题"},
                "count": {"type": "integer", "description": "要返回的新闻数"}
            },
            "required": ["keyword"]
        }
    }
}