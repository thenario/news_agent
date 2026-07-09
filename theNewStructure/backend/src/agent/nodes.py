from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI

from src.models import AgentState
from src.tools.search import search_latest_news
from src.tools.news_processor import dedup_articles_tool, cluster_articles_tool
from src.tools.diversity_tool import diversify, evaluate_diversity
from src.tools.fidelity_tool import check_fidelity


# LLM 客户端单例（延迟初始化）
#这是什么语法
_client: OpenAI | None = None


#.env的作用范围有多大
#global是什么关键词
def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.getenv("DEEPSEEK_KEY"),
            base_url=os.getenv("BASE_URL"),
        )
    return _client


def _get_model() -> str:
    return os.getenv("MODEL_NAME", "deepseek-chat")


# 工具映射
TOOL_MAP = {
    "search_latest_news": search_latest_news,
    "dedup_articles_tool": dedup_articles_tool,
    "cluster_articles_tool": cluster_articles_tool,
    "diversify": diversify,
    "evaluate_diversity": evaluate_diversity,
    "check_fidelity": check_fidelity,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_latest_news",
            "description": "搜索特定关键词的最新新闻资讯",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "count": {"type": "integer", "description": "返回数量"},
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dedup_articles_tool",
            "description": "对新闻文章进行去重处理",
            "parameters": {
                "type": "object",
                "properties": {
                    "articles": {"type": "array", "items": {"type": "object"}, "description": "文章列表"},
                    "method": {"type": "string", "enum": ["url", "title", "content", "all"], "description": "去重方法"},
                    "threshold": {"type": "number", "description": "相似度阈值"},
                },
                "required": ["articles"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cluster_articles_tool",
            "description": "对新闻文章进行聚类处理",
            "parameters": {
                "type": "object",
                "properties": {
                    "articles": {"type": "array", "items": {"type": "object"}, "description": "文章列表"},
                    "method": {"type": "string", "enum": ["category", "tfidf", "hybrid"], "description": "聚类方法"},
                    "num_clusters": {"type": "integer", "description": "期望聚类数量"},
                    "threshold": {"type": "number", "description": "相似度阈值"},
                },
                "required": ["articles"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "diversify",
            "description": "对推荐文章列表进行多样性优化，使用MMR算法平衡相关性和多样性",
            "parameters": {
                "type": "object",
                "properties": {
                    "articles": {"type": "array", "items": {"type": "object"}, "description": "文章列表"},
                    "limit": {"type": "integer", "description": "返回文章数量"},
                    "lambda_param": {"type": "number", "description": "相关性权重(0~1)"},
                },
                "required": ["articles"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "evaluate_diversity",
            "description": "评估文章列表的多样性得分",
            "parameters": {
                "type": "object",
                "properties": {
                    "articles": {"type": "array", "items": {"type": "object"}, "description": "文章列表"},
                },
                "required": ["articles"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_fidelity",
            "description": "检查摘要与原始文本的忠实度，评估是否存在幻觉",
            "parameters": {
                "type": "object",
                "properties": {
                    "original_text": {"type": "string", "description": "原始文本"},
                    "summary": {"type": "string", "description": "待校验的摘要"},
                },
                "required": ["original_text", "summary"],
            },
        },
    },
]


# PLANNER 节点 —— 分析查询，制定执行计划
PLANNER_SYSTEM = """你是一个新闻深挖助理的规划模块。你的职责是：
1. 分析用户查询的意图
2. 制定工具调用计划（按顺序列出需要调用的工具及参数）
3. 输出结构化的执行计划

可用工具：
- search_latest_news(keyword, count) - 搜索新闻
- dedup_articles_tool(articles, method, threshold) - 去重
- cluster_articles_tool(articles, method, num_clusters) - 聚类
- diversify(articles, limit, lambda_param) - 多样性优化
- evaluate_diversity(articles) - 评估多样性
- check_fidelity(original_text, summary) - 忠实度检查

规则：
- 必须先搜索，再进行后续处理（去重→聚类→多样性优化→评估）
- 如果是反思后的重新规划，要针对反思中指出的问题调整计划
- 用简洁的JSON格式输出计划，包含 steps 数组，每个step有 tool 和 args
- 只输出JSON，不要其他文字"""


def planner(state: AgentState) -> dict:
    """规划节点：分析查询，生成执行计划"""
    #这里的list（state。get。。。）是什么意思，有什么作用
    #state是什么东西
    client = _get_client()
    messages = list(state.get("messages", []))

    # 构建用户消息
    query = state.get("query", "")
    reflection = state.get("reflection")
    iteration = state.get("iteration", 0)

    user_content = f"用户查询: {query}"
    if state.get("articles"):
        user_content += f"\n当前已有 {len(state['articles'])} 篇文章"
    if reflection:
        user_content += f"\n\n[反思反馈] {reflection}"
#这里的usercontent是什么样的
    messages.append({"role": "system", "content": PLANNER_SYSTEM})
    messages.append({"role": "user", "content": user_content})

    response = client.chat.completions.create(
        model=_get_model(),
        messages=messages,
        temperature=0.3,
    )
#这里的plantext是什么
    plan_text = response.choices[0].message.content or ""

    # 尝试解析计划中的工具调用步骤
    #这里的能拿到调用的方法吗，要调用的方法不是存在response的toolcalls吗
    tool_calls = _parse_plan_to_tool_calls(plan_text)

    return {
        "plan": plan_text,
        "tool_calls": tool_calls,
        "messages": messages + [{"role": "assistant", "content": plan_text}],
        "iteration": iteration + 1,
    }

#这里是怎么提取出方法的，详细解释下面这段的执行过程，jsonload是什么
def _parse_plan_to_tool_calls(plan_text: str) -> list[dict]:
    """从计划文本中解析出工具调用步骤"""
    try:
        # 尝试提取JSON
        json_start = plan_text.find("{")
        json_end = plan_text.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            plan_json = json.loads(plan_text[json_start:json_end])
            steps = plan_json.get("steps", [])
            return [
                {"tool": step["tool"], "args": step.get("args", {})}
                for step in steps
                if step.get("tool") in TOOL_MAP
            ]
    except (json.JSONDecodeError, KeyError):
        pass
    return []


# EXECUTOR 节点 —— 按计划依次执行工具
def executor(state: AgentState) -> dict:
    #toolcalls是什么时候存进state的，我没看出到
    """执行节点：按计划调用工具"""
    tool_calls = state.get("tool_calls", [])
    articles = list(state.get("articles", []))
    tool_results = list(state.get("tool_results", []))

    # 返回文章列表的工具集合
    ARTICLE_PRODUCING_TOOLS = {
        "search_latest_news",
        "dedup_articles_tool",
        "cluster_articles_tool",
        "diversify",
    }

    for tc in tool_calls:
        tool_name = tc.get("tool")
        tool_args = tc.get("args", {})

        if tool_name not in TOOL_MAP:
            tool_results.append({
                "tool": tool_name,
                "status": "error",
                "result": f"未知工具: {tool_name}",
            })
            continue

        try:
            func = TOOL_MAP[tool_name]
            result = func(**tool_args)

            # 根据返回类型更新 articles
            if isinstance(result, dict) and "articles" in result:
                # dedup_articles_tool / cluster_articles_tool 返回带 articles 键的 dict
                articles = result["articles"]
            elif isinstance(result, list):
                # diversify 返回 List[Dict]，search_latest_news 返回 JSON str → 解析后也是 list
                articles = result
            elif isinstance(result, str):
                # search_latest_news 返回 json.dumps 的字符串
                try:
                    parsed = json.loads(result)
                    if isinstance(parsed, list):
                        articles = parsed
                    elif isinstance(parsed, dict) and "articles" in parsed:
                        articles = parsed["articles"]
                except json.JSONDecodeError:
                    pass
            # evaluate_diversity 返回 Tuple, check_fidelity 返回 Dict(无articles)
            # 这两者不需要更新 articles

            tool_results.append({
                "tool": tool_name,
                "status": "success",
                "result": str(result)[:500],
            })
        except Exception as e:
            tool_results.append({
                "tool": tool_name,
                "status": "error",
                "result": str(e),
            })

    return {
        "articles": articles,
        "tool_results": tool_results,
    }


# EVALUATOR 节点 —— 评估执行结果质量
EVALUATOR_SYSTEM = """你是一个质量评估模块。你的职责是评估新闻处理流程的结果质量。

评估维度：
1. **完整性** (0-1): 是否完成了用户请求的所有步骤
2. **数据质量** (0-1): 文章数量是否充足，内容是否有价值
3. **多样性** (0-1): 来源和观点是否多元
4. **忠实度** (0-1): 摘要是否忠实于原文

输出JSON格式：
{
  "score": 0.0-1.0的综合分,
  "completeness": 0.0-1.0,
  "data_quality": 0.0-1.0,
  "diversity": 0.0-1.0,
  "faithfulness": 0.0-1.0,
  "passed": true/false (score >= 0.6 为通过),
  "issues": ["问题1", "问题2"]
}

只输出JSON，不要其他文字。"""


def evaluator(state: AgentState) -> dict:
    """评估节点：检查执行结果质量"""
    client = _get_client()
    articles = state.get("articles", [])
    tool_results = state.get("tool_results", [])
    query = state.get("query", "")

    # 先用工具进行客观评估
    diversity_score, category_entropy = 0.0, 0.0
    if len(articles) >= 2:
        try:
            diversity_score, category_entropy = evaluate_diversity(articles)
        except Exception:
            pass

    # 忠实度抽样检查
    fidelity_results = []
    for article in articles[:3]:  # 抽样3篇
        if article.get("summary") and article.get("content"):
            try:
                fid = check_fidelity(article["content"], article["summary"])
                fidelity_results.append(fid)
            except Exception:
                pass

    avg_fidelity = 0.0
    if fidelity_results:
        avg_fidelity = sum(f.get("fidelity_score", 0) for f in fidelity_results) / len(fidelity_results)

    # 构建评估prompt
    eval_content = f"""用户查询: {query}
文章数量: {len(articles)}
工具执行结果: {json.dumps(tool_results[-5:], ensure_ascii=False)[:800]}
客观多样性得分: {diversity_score:.2f}
客观类别熵: {category_entropy:.2f}
客观忠实度均值: {avg_fidelity:.2f}"""

    messages = [
        {"role": "system", "content": EVALUATOR_SYSTEM},
        {"role": "user", "content": eval_content},
    ]

    response = client.chat.completions.create(
        model=_get_model(),
        messages=messages,
        temperature=0.2,
    )

    eval_text = response.choices[0].message.content or ""
    evaluation = _parse_evaluation(eval_text)

    # 融合客观指标
    #下面这是什么意思
    if diversity_score > 0:
        evaluation["objective_diversity"] = round(diversity_score, 4)
    if avg_fidelity > 0:
        evaluation["objective_fidelity"] = round(avg_fidelity, 4)

    return {
        "evaluation": evaluation,
        "messages": state.get("messages", []) + [
            {"role": "assistant", "content": f"[评估结果] {eval_text}"}
        ],
    }

#详细解释这段
def _parse_evaluation(text: str) -> dict:
    """解析评估结果JSON"""
    try:
        json_start = text.find("{")
        json_end = text.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            return json.loads(text[json_start:json_end])
    except (json.JSONDecodeError, KeyError):
        pass
    return {"score": 0.5, "passed": False, "issues": ["评估解析失败"]}


# REFLECTOR 节点 —— 反思失败原因，提出改进方向
REFLECTOR_SYSTEM = """你是一个反思模块。当前新闻处理流程的评估未通过，你需要：

1. 分析评估中指出的每个问题
2. 找出根本原因（工具参数不当？步骤遗漏？数据不足？）
3. 提出具体的改进建议

输出格式：
- 问题分析：逐条分析每个issue
- 根因定位：最核心的1-2个原因
- 改进建议：具体的、可操作的调整方案（如修改工具参数、增加搜索关键词等）

保持简洁，聚焦于可操作的改进。"""


def reflector(state: AgentState) -> dict:
    """反思节点：分析失败原因，提出改进"""
    client = _get_client()
    evaluation = state.get("evaluation", {})
    tool_results = state.get("tool_results", [])
    query = state.get("query", "")
    iteration = state.get("iteration", 0)

    reflect_content = f"""用户查询: {query}
当前迭代: 第{iteration}次
评估结果: {json.dumps(evaluation, ensure_ascii=False)}
工具执行记录: {json.dumps(tool_results[-3:], ensure_ascii=False)[:600]}"""

    messages = [
        {"role": "system", "content": REFLECTOR_SYSTEM},
        {"role": "user", "content": reflect_content},
    ]

    response = client.chat.completions.create(
        model=_get_model(),
        messages=messages,
        temperature=0.5,
    )

    reflection = response.choices[0].message.content or ""

    return {
        "reflection": reflection,
        "messages": state.get("messages", []) + [
            {"role": "assistant", "content": f"[反思] {reflection}"}
        ],
    }


# SYNTHESIZER 节点 —— 合成最终响应
SYNTHESIZER_SYSTEM = """你是一个新闻深挖助理。根据处理结果，为用户生成清晰、有价值的最终回复。

要求：
1. 如果有文章数据，按主题/类别组织呈现
2. 突出关键信息和洞察
3. 标注信息来源
4. 简明扼要，避免冗余
5. 如果有评估指标（多样性、忠实度），简要提及"""


def synthesizer(state: AgentState) -> dict:
    """合成节点：生成最终响应（非流式，供 graph.invoke 使用）"""
    full_text = ""
    for chunk in synthesizer_stream(state):
        if chunk.startswith("data: "):
            # 从 SSE 事件中提取文本内容
            try:
                event_data = json.loads(chunk[6:])
                if event_data.get("type") == "content":
                    full_text += event_data.get("content", "")
            except (json.JSONDecodeError, KeyError):
                pass

    return {
        "final_response": full_text,
        "messages": state.get("messages", []) + [
            {"role": "assistant", "content": full_text}
        ],
    }


def synthesizer_stream(state: AgentState):
    client = _get_client()
    articles = state.get("articles", [])
    evaluation = state.get("evaluation", {})
    query = state.get("query", "")
    iteration = state.get("iteration", 0)

    # 发送进度事件
    yield f"data: {json.dumps({'type': 'progress', 'node': 'synthesizer', 'message': f'正在生成最终回复（第{iteration}轮）...'}, ensure_ascii=False)}\n\n"

    # 准备文章摘要（限制长度）
    article_summaries = []
    for a in articles[:10]:
        article_summaries.append({
            "title": a.get("title", ""),
            "source": a.get("source", ""),
            "category": a.get("category"),
            "summary": a.get("summary", "")[:200] if a.get("summary") else "",
        })

    synth_content = f"""用户查询: {query}
处理后的文章数量: {len(articles)}
文章列表: {json.dumps(article_summaries, ensure_ascii=False)[:1500]}
评估指标: {json.dumps(evaluation, ensure_ascii=False)[:300]}"""

    messages = [
        {"role": "system", "content": SYNTHESIZER_SYSTEM},
        {"role": "user", "content": synth_content},
    ]

    # 流式调用 LLM
    response = client.chat.completions.create(
        model=_get_model(),
        messages=messages,
        temperature=0.7,
        stream=True,
    )

    full_text = ""
    for chunk in response:
        if chunk.choices and chunk.choices[0].delta.content:
            content = chunk.choices[0].delta.content
            full_text += content
            yield f"data: {json.dumps({'type': 'content', 'content': content}, ensure_ascii=False)}\n\n"

    # 发送完成事件
    yield f"data: {json.dumps({'type': 'done', 'articles_count': len(articles), 'iteration': iteration}, ensure_ascii=False)}\n\n"