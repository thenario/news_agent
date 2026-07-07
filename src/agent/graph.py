from langgraph.graph import END, StateGraph

from src.models import AgentState, Article
from Agent.tools.diversity_tool import diversify as diversity_rerank, evaluate_diversity

MOCK_ARTICLES: list[Article] = [
    {
        "id": "1",
        "title": "OpenAI 发布 GPT-5，推理能力大幅提升",
        "content": "OpenAI 今日正式发布 GPT-5 模型，在数学推理、代码生成和多模态理解方面取得显著突破，性能较上一代提升约 40%。",
        "source": "36氪",
        "url": "https://example.com/1",
        "published_at": "2026-07-06",
        "category": "科技",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "2",
        "title": "中国男足世预赛击败日本队",
        "content": "世界杯亚洲区预选赛今晚结束争夺，中国男足在主场以 2:1 击败日本队，取得关键三分，出线形势大好。",
        "source": "体坛周报",
        "url": "https://example.com/2",
        "published_at": "2026-07-06",
        "category": "体育",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "3",
        "title": "央行宣布下调贷款市场报价利率",
        "content": "中国人民银行今日宣布下调一年期和五年期贷款市场报价利率各 25 个基点，旨在降低实体经济融资成本，提振市场信心。",
        "source": "财经网",
        "url": "https://example.com/3",
        "published_at": "2026-07-05",
        "category": "财经",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "4",
        "title": "中美外交高层在日内瓦举行会谈",
        "content": "中美两国高级外交代表在日内瓦举行新一轮会谈，双方就经贸关系、气候变化等议题交换意见，同意继续保持沟通。",
        "source": "新华社",
        "url": "https://example.com/4",
        "published_at": "2026-07-05",
        "category": "国际",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "5",
        "title": "2026年暑期档电影总票房突破80亿",
        "content": "据统计，截至昨日2026年暑期档电影总票房已突破 80 亿元，多部国产影片表现出色，创历史同期新高。",
        "source": "新浪娱乐",
        "url": "https://example.com/5",
        "published_at": "2026-07-04",
        "category": "娱乐",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "6",
        "title": "苹果发布新款 MacBook Pro 搭载 M4 芯片",
        "content": "苹果公司今晚发布新一代 MacBook Pro，搭载自研 M4 芯片，性能较 M3 提升最高 50%，续航长达 22 小时。",
        "source": "IT之家",
        "url": "https://example.com/6",
        "published_at": "2026-07-04",
        "category": "科技",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "7",
        "title": "NBA 总决赛即将开打",
        "content": "NBA 总决赛将于本周六正式开打，对阵双方是凯尔特人与掘金，这也是两队首次在总决赛中相遇。",
        "source": "腾讯体育",
        "url": "https://example.com/7",
        "published_at": "2026-07-03",
        "category": "体育",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "8",
        "title": "A股三大指数集体收涨，沪指重回3200点",
        "content": "A 股三大指数今日集体收涨，沪指涨 1.2% 重回 3200 点上方，深成指涨 1.8%，创业板指涨 2.1%，成交额显著放大。",
        "source": "证券时报",
        "url": "https://example.com/8",
        "published_at": "2026-07-03",
        "category": "财经",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "9",
        "title": "欧盟通过人工智能监管法案",
        "content": "欧洲议会今日正式通过《人工智能监管法案》，对高风险 AI 系统实施严格监管，违规企业面临最高全球营收 6% 的罚款。",
        "source": "环球网",
        "url": "https://example.com/9",
        "published_at": "2026-07-02",
        "category": "国际",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
    {
        "id": "10",
        "title": "国产科幻电影《流浪地球3》定档",
        "content": "郭帆导演宣布《流浪地球3》正式定档 2027 年春节档，影片将讲述人类寻找新家园的最终篇章。",
        "source": "猫眼电影",
        "url": "https://example.com/10",
        "published_at": "2026-07-02",
        "category": "娱乐",
        "summary": None,
        "faithfulness_score": None,
        "diversity_rank": None,
    },
]


def get_mock_articles() -> list[Article]:
    """Return a fresh copy of mock articles for each invocation."""
    return [dict(a) for a in MOCK_ARTICLES]


# ---------- LangGraph Nodes (mock) ----------

def fetch_news(state: AgentState) -> dict:
    return {"articles": get_mock_articles()}


def classify(state: AgentState) -> dict:
    # Already classified in mock data — pass through
    return {}


def dedup(state: AgentState) -> dict:
    # TODO: implement real dedup algorithm (🚫 no AI)
    return {}


def summarize(state: AgentState) -> dict:
    articles = state.get("articles", [])
    for a in articles:
        a["summary"] = a["content"][:60] + "……"
    return {"articles": articles}


def faithfulness(state: AgentState) -> dict:
    # TODO: implement real faithfulness check (🚫 no AI)
    articles = state.get("articles", [])
    for a in articles:
        a["faithfulness_score"] = 0.95
    return {"articles": articles}


def diversify(state: AgentState) -> dict:
    articles = state.get("articles", [])
    if not articles:
        return {"articles": articles}
    
    relevance_scores = [1.0 - (i / len(articles)) * 0.1 for i in range(len(articles))]
    
    diversified = diversity_rerank(articles, relevance_scores=relevance_scores, limit=len(articles), lambda_param=0.7, category_quota=1)
    
    for i, a in enumerate(diversified):
        a["diversity_rank"] = i + 1
    
    return {"articles": diversified}


def recommend(state: AgentState) -> dict:
    return {}


def deep_dive(state: AgentState) -> dict:
    query = state.get("query", "")
    return {
        "deep_dive_context": {
            "response": f"针对「{query}」的深挖：这是一个模拟回复。在实际运行中，LLM 会结合原文上下文生成详细、有针对性的回答。",
        }
    }


def route_after_recommend(state: AgentState) -> str:
    if state.get("query"):
        return "deep_dive"
    return END


# ---------- Build Graph ----------

def build_graph():
    builder = StateGraph(AgentState)

    builder.add_node("fetch_news", fetch_news)
    builder.add_node("classify", classify)
    builder.add_node("dedup", dedup)
    builder.add_node("summarize", summarize)
    builder.add_node("faithfulness", faithfulness)
    builder.add_node("diversify", diversify)
    builder.add_node("recommend", recommend)
    builder.add_node("deep_dive", deep_dive)

    builder.set_entry_point("fetch_news")

    builder.add_edge("fetch_news", "classify")
    builder.add_edge("classify", "dedup")
    builder.add_edge("dedup", "summarize")
    builder.add_edge("summarize", "faithfulness")
    builder.add_edge("faithfulness", "diversify")
    builder.add_edge("diversify", "recommend")

    builder.add_conditional_edges("recommend", route_after_recommend)
    builder.add_edge("deep_dive", END)

    return builder.compile()
