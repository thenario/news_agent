from __future__ import annotations

import json
from typing import Generator

from langgraph.graph import StateGraph, END

from src.models import AgentState
from src.agent.nodes import planner, executor, evaluator, reflector, synthesizer, synthesizer_stream


# 条件路由函数

def evaluate_route(state: AgentState) -> str:
    evaluation = state.get("evaluation", {})
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 3)

    if evaluation.get("passed", False):
        return "synthesizer"

    if iteration >= max_iterations:
        return "synthesizer"

    return "reflector"


# 构建 Graph

#解释下面的节点是怎么编排的
def build_graph():
    """
    构建并编译 Reflective News Agent 的 LangGraph 状态图。

    Returns:
        CompiledGraph: 可通过 .invoke(state) 或 .stream(state) 执行的编译图
    """
    #这里是什么意思
    graph_builder = StateGraph(AgentState)

    # ---- 添加节点 ----
    graph_builder.add_node("planner", planner)
    graph_builder.add_node("executor", executor)
    graph_builder.add_node("evaluator", evaluator)
    graph_builder.add_node("reflector", reflector)
    graph_builder.add_node("synthesizer", synthesizer)

    # ---- 设置入口 ----
    graph_builder.set_entry_point("planner")

    # ---- 添加边 ----
    graph_builder.add_edge("planner", "executor")
    graph_builder.add_edge("executor", "evaluator")

    graph_builder.add_conditional_edges(
        "evaluator",
        evaluate_route,
        {
            "synthesizer": "synthesizer",
            "reflector": "reflector",
        },
    )

    graph_builder.add_edge("reflector", "planner")
    graph_builder.add_edge("synthesizer", END)

    return graph_builder.compile()


# 同步调用

def run_graph(query: str, max_iterations: int = 3) -> AgentState:
    """
    同步执行完整工作流，阻塞直到完成。

    Args:
        query: 用户查询文本
        max_iterations: 最大反思迭代次数（默认3次）

    Returns:
        最终的 AgentState，包含 final_response
    """
    graph = build_graph()

    initial_state: AgentState = {
        "articles": [],
        "user_profile": {},
        "query": query,
        "deep_dive_context": None,
        "messages": [],
        "plan": None,
        "tool_calls": [],
        "tool_results": [],
        "evaluation": None,
        "reflection": None,
        "iteration": 0,
        "max_iterations": max_iterations,
        "final_response": None,
    }

    return graph.invoke(initial_state)#invoke传什么参数是规定好的嘛


# 流式调用

#这和另一条堵塞的执行是怎么完成配合的
#整个的流式输出是怎么完成的
def stream_graph(query: str, max_iterations: int = 3) -> Generator[str, None, None]:
    """
    流式执行工作流，yield SSE 格式的事件字符串。

    与 run_graph 不同，此函数手动编排节点执行顺序，
    在 synthesizer 阶段使用流式 LLM 输出。

    事件格式（SSE）:
      data: {"type": "progress", "node": "planner", "message": "正在规划..."}
      data: {"type": "progress", "node": "executor", "message": "正在执行工具..."}
      data: {"type": "progress", "node": "evaluator", "message": "正在评估..."}
      data: {"type": "progress", "node": "reflector", "message": "正在反思..."}
      data: {"type": "eval_result", "passed": false, "score": 0.4, "issues": [...]}
      data: {"type": "content", "content": "流式文本片段"}
      data: {"type": "done", "articles_count": 5, "iteration": 2}

    Args:
        query: 用户查询文本
        max_iterations: 最大反思迭代次数

    Yields:
        SSE 格式的事件字符串 (data: {...}\\n\\n)
    """
    state: AgentState = {
        "articles": [],
        "user_profile": {},
        "query": query,
        "deep_dive_context": None,
        "messages": [],
        "plan": None,
        "tool_calls": [],
        "tool_results": [],
        "evaluation": None,
        "reflection": None,
        "iteration": 0,
        "max_iterations": max_iterations,
        "final_response": None,
    }

    # ---- 手动编排节点执行，支持流式输出 ----
    for iteration in range(max_iterations + 1):
        # PLANNER
        yield _sse_event("progress", node="planner", message=f"正在规划执行方案（第{iteration + 1}轮）...")
        planner_result = planner(state)
        state.update(planner_result)

        # EXECUTOR
        yield _sse_event("progress", node="executor", message="正在执行工具调用...")
        executor_result = executor(state)
        state.update(executor_result)

        # 发送工具执行结果摘要
        tool_results = state.get("tool_results", [])
        if tool_results:
            yield _sse_event(
                "tool_results",
                results=[{"tool": r.get("tool"), "status": r.get("status")} for r in tool_results[-5:]],
            )

        # EVALUATOR
        yield _sse_event("progress", node="evaluator", message="正在评估结果质量...")
        evaluator_result = evaluator(state)
        state.update(evaluator_result)

        # 发送评估结果
        evaluation = state.get("evaluation", {})
        yield _sse_event(
            "eval_result",
            passed=evaluation.get("passed", False),
            score=evaluation.get("score", 0),
            issues=evaluation.get("issues", []),
        )

        # 判断路由
        should_end = evaluation.get("passed", False) or state.get("iteration", 0) >= max_iterations

        if should_end:
            # SYNTHESIZER（流式输出）
            yield _sse_event("progress", node="synthesizer", message="正在生成最终回复...")
            for chunk in synthesizer_stream(state):
                yield chunk
            # 更新 state 中的 final_response
            state["final_response"] = state.get("final_response") or ""
            return
        else:
            # REFLECTOR
            yield _sse_event("progress", node="reflector", message="评估未通过，正在反思改进方案...")
            reflector_result = reflector(state)
            state.update(reflector_result)

            # 发送反思摘要
            reflection_text = state.get("reflection", "")
            if reflection_text:
                yield _sse_event("reflection", summary=reflection_text[:200])

    # 兜底：如果循环结束仍未通过，强制合成
    yield _sse_event("progress", node="synthesizer", message="已达最大迭代次数，正在生成最终回复...")
    for chunk in synthesizer_stream(state):
        yield chunk


def _sse_event(event_type: str, **kwargs) -> str:
    """构造 SSE 事件字符串"""
    data = {"type": event_type, **kwargs}
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"