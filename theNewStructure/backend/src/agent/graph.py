import uuid
import datetime
from src.models import AgentState

class MockGraph:
    """为了让项目直接跑起来的模拟 Graph，你需要换成你真实的 LangGraph 代码"""
    def invoke(self, state: AgentState):
        # 这里应该是真实的爬虫、LLM分类、忠实度打分逻辑
        # ...
        mock_article = {
            "id": str(uuid.uuid4()),
            "title": "DeepSeek-V3 正式发布",
            "content": "今日，深度求索公司正式发布了V3版本大模型，在多项评测中比肩GPT-4o...",
            "source": "AI前线",
            "url": "http://example.com",
            "published_at": datetime.datetime.now().strftime("%Y-%m-%d"),
            "category": "科技",
            "summary": "DeepSeek发布最新一代V3大模型，性能卓越。",
            "faithfulness_score": 0.95,
            "diversity_rank": 1
        }
        state["articles"] = [mock_article]
        return state

def build_graph():
    # 在这里构建并返回你真实的 LangGraph graph 对象
    # 例如：
    # graph_builder = StateGraph(AgentState)
    # graph_builder.add_node("fetch", fetch_node)
    # ...
    # return graph_builder.compile()
    return MockGraph()