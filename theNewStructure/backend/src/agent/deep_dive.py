import os
import json
from openai import OpenAI
from src.tools.search import search_latest_news, news_tool_schema

class DeepDiveAgent:
    def __init__(self):
        # 初始化时不绑定具体的记忆，只绑定客户端和配置
        self.client = OpenAI(
            api_key=os.getenv("DEEPSEEK_KEY"),
            base_url=os.getenv("BASE_URL")
        )
        self.model_name = os.getenv("MODEL_NAME", "deepseek-chat")
        
        # 注册工具
        self.tools = [news_tool_schema]
        self.tool_map = {"search_latest_news": search_latest_news}

    def chat(self, user_message: str, chat_history: list, article_context: str):
        """
        user_message: 用户本次的问题
        chat_history: 前端传过来的历史记录，格式如 [{"role": "user", "content": "..."}]
        article_context: 用户当前正在追问的文章内容
        """
        # 1. 动态构建本次请求的上下文
        system_prompt = (
            "你是一个专业的新闻深挖助理(A10)。"
            f"用户目前正在阅读这篇新闻：\n《{article_context}》\n"
            "请基于该新闻内容或调用搜索工具，客观、清晰地回答用户的追问。"
        )
        
        messages = [{"role": "system", "content": system_prompt}]
        
        # 将前端传来的历史记录拼进去
        if chat_history:
            messages.extend(chat_history)
            
        # 加入用户当前的问题
        messages.append({"role": "user", "content": user_message})

        # 2. 调用大模型
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            tools=self.tools,
            temperature=0.3
        )
        message = response.choices[0].message
        messages.append(message)

        # 3. 处理工具调用逻辑
        if message.tool_calls:
            for tool_call in message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                
                if func_name in self.tool_map:
                    target_func = self.tool_map[func_name]
                    try:
                        result_str = str(target_func(**func_args))
                    except Exception as e:
                        result_str = f"工具报错: {str(e)}"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_str
                    })
            
            # 工具调用完，带着工具的结果再请求一次
            final_response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages
            )
            return final_response.choices[0].message.content
            
        return message.content