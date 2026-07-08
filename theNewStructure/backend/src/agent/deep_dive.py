import os
import json
from openai import OpenAI
from src.tools.search import search_latest_news, news_tool_schema
from src.tools.news_processor import (
    dedup_articles_tool,
    cluster_articles_tool,
    dedup_tool_schema,
    cluster_tool_schema,
)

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
            "请客观、清晰地回答用户的追问。"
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
            stream=True
        )

        tool_calls_to_make = []
        
        # 2. 循环读取流式区块
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            
            # 情况 A：如果模型在吐正文文本
            if delta.content:
                yield delta.content # 实时将文本吐给外层的 FastAPI 路由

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
    def chat_pure(self, user_message: str, chat_history: list):
        """
        纯对话测试的流式生成器
        """
        # 简化系统提示词，不绑定任何文章
        system_prompt = "你是一个聪明的 AI 助理，请简洁明了地回答用户的问题。"
        
        messages = [{"role": "system", "content": system_prompt}]
        if chat_history:
            messages.extend(chat_history)
        messages.append({"role": "user", "content": user_message})

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=0.7,
            stream=True 
        )

        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content