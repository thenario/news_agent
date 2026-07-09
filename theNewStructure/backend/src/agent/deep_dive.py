import os
import json
from openai import OpenAI
from src.tools.search import search_latest_news, news_tool_schema
from src.tools.news_processor import dedup_articles_tool, cluster_articles_tool, dedup_tool_schema, cluster_tool_schema

class DeepDiveAgent:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DEEPSEEK_KEY"),
            base_url=os.getenv("BASE_URL")
        )
        self.model_name = os.getenv("MODEL_NAME", "deepseek-chat")
        self.tools = [news_tool_schema, dedup_tool_schema, cluster_tool_schema]
        self.tool_map = {
            "search_latest_news": search_latest_news,
            "dedup_articles_tool": dedup_articles_tool,
            "cluster_articles_tool": cluster_articles_tool,
        }

    def chat(self, user_message: str, chat_history: list, article_context: str):
        """
        流式生成器函数
        """
        system_prompt = (
            "你是一个专业的新闻深挖助理(A10)。"
            f"用户目前正在阅读这篇新闻：\n《{article_context}》\n"
            "请基于该新闻内容或调用搜索工具，客观、清晰地回答用户的追问。"
        )
        
        messages = [{"role": "system", "content": system_prompt}]
        if chat_history:
            messages.extend(chat_history)
        messages.append({"role": "user", "content": user_message})

        # 1. 开启大模型流式调用
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            tools=self.tools,
            temperature=0.3,
            stream=True  # 👈 必须为 True
        )

        tool_calls_to_make = []
        
        # 2. 循环读取流式区块
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            
            # 情况 A：如果模型在吐正文文本
            if delta.content:
                yield delta.content # 👈 实时将文本吐给外层的 FastAPI 路由

            # 情况 B：如果模型决定调用工具（流式状态下工具调用需要累加参数）
            if delta.tool_calls:
                for tool_call in delta.tool_calls:
                    if len(tool_calls_to_make) <= tool_call.index:
                        tool_calls_to_make.append({
                            "id": tool_call.id,
                            "name": tool_call.function.name,
                            "arguments": ""
                        })
                    if tool_call.function.arguments:
                        tool_calls_to_make[tool_call.index]["arguments"] += tool_call.function.arguments

        # 3. 如果触发了工具调用，流式结束循环后在此统一执行工具
        if tool_calls_to_make:
            # 拼装中间的 assistant 消息结构
            assistant_tool_message = {
                "role": "assistant",
                "tool_calls": [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {"name": tc["name"], "arguments": tc["arguments"]}
                    } for tc in tool_calls_to_make
                ]
            }
            messages.append(assistant_tool_message)

            # 执行具体工具
            for tc in tool_calls_to_make:
                func_name = tc["name"]
                func_args = json.loads(tc["arguments"]) if tc["arguments"] else {}
                
                if func_name in self.tool_map:
                    target_func = self.tool_map[func_name]
                    try:
                        result_str = str(target_func(**func_args))
                    except Exception as e:
                        result_str = f"工具报错: {str(e)}"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result_str
                    })
            
            # 工具执行完后，进行最终的二次流式调用回复用户
            final_response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                stream=True
            )
            for chunk in final_response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
    def chat_pure(self, user_message: str, chat_history: list, articles: list = None):
        """
        纯对话测试的流式生成器（支持工具调用）
        
        Args:
            user_message: 用户消息
            chat_history: 对话历史
            articles: 文章列表（可选），用于去重和聚类
        """
        system_prompt = """你是一个专业的新闻深挖助理(A10)。
你必须根据用户的请求调用相应的工具来完成任务：

可用工具：
1. search_latest_news(keyword, count) - 搜索特定关键词的新闻，keyword是搜索关键词，count是返回数量
2. dedup_articles_tool(articles, method, threshold) - 对新闻文章进行去重
3. cluster_articles_tool(articles, method, n_clusters) - 对新闻文章进行聚类

执行规则：
- 如果用户要求搜索新闻（如"搜索马斯克新闻"），必须调用 search_latest_news，正确传递keyword参数
- 如果用户要求去重新闻（如"把新闻去重"），必须调用 dedup_articles_tool
- 如果用户要求聚类新闻（如"把新闻分类"），必须调用 cluster_articles_tool
- 如果用户要求多步操作（如"搜索马斯克新闻然后去重和聚类"），按顺序调用多个工具

请仔细分析用户的问题，正确识别关键词并传递给搜索工具。"""
        
        articles = None
        
        messages = [{"role": "system", "content": system_prompt}]
        if chat_history:
            messages.extend(chat_history)
        messages.append({"role": "user", "content": user_message})

        import re
        search_keywords = ["搜索", "查找", "最新", "新闻", "马斯克"]
        need_tool = any(keyword in user_message for keyword in search_keywords)
        
        tool_choice = "auto"
        if need_tool:
            tool_choice = {"type": "function", "function": {"name": "search_latest_news"}}
        
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            tools=self.tools,
            tool_choice=tool_choice,
            temperature=0.7,
            stream=True 
        )

        tool_calls_to_make = []
        
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            
            if delta.content:
                yield delta.content

            if delta.tool_calls:
                for tool_call in delta.tool_calls:
                    if len(tool_calls_to_make) <= tool_call.index:
                        tool_calls_to_make.append({
                            "id": tool_call.id,
                            "name": tool_call.function.name,
                            "arguments": ""
                        })
                    if tool_call.function.arguments:
                        tool_calls_to_make[tool_call.index]["arguments"] += tool_call.function.arguments

        if tool_calls_to_make:
            assistant_tool_message = {
                "role": "assistant",
                "tool_calls": [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {"name": tc["name"], "arguments": tc["arguments"]}
                    } for tc in tool_calls_to_make
                ]
            }
            messages.append(assistant_tool_message)

            for tc in tool_calls_to_make:
                func_name = tc["name"]
                func_args = json.loads(tc["arguments"]) if tc["arguments"] else {}
                
                if func_name in self.tool_map:
                    target_func = self.tool_map[func_name]
                    try:
                        result_str = str(target_func(**func_args))
                    except Exception as e:
                        result_str = f"工具报错: {str(e)}"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result_str
                    })
            
            final_response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                stream=True
            )
            for chunk in final_response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content