import json
from openai import OpenAI

class NewsAgent:
    def __init__(self, api_key: str, base_url: str, model_name: str, system_prompt: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model_name = model_name
        # 注意：为了让每次API请求都是独立的，memory应该在每次对话时传入，或者按用户Session隔离。
        # 这里为了简化，保留原来的结构
        self.memory = [{"role": "system", "content": system_prompt}]
        self.tools = []
        self.tool_map = {}

    def register_tool(self, tool_schema: dict, tool_function: callable):
        self.tools.append(tool_schema)
        self.tool_map[tool_schema["function"]["name"]] = tool_function
        
    def chat(self, user_input: str):
        self.memory.append({"role": "user", "content": user_input})

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=self.memory,
            tools=self.tools if self.tools else None,
            temperature=0.3
        )

        message = response.choices[0].message
        self.memory.append(message)

        if message.tool_calls:
            for tool_call in message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                
                if func_name in self.tool_map:
                    target_func = self.tool_map[func_name]
                    try:
                        result = target_func(**func_args)
                        result_str = str(result)
                    except Exception as e:
                        result_str = f"工具执行报错: {str(e)}"

                    self.memory.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_str
                    })
                
            final_response = self.client.chat.completions.create(
                model=self.model_name,
                messages=self.memory
            )
            final_content = final_response.choices[0].message.content
            self.memory.append({"role": "assistant", "content": final_content})
            return final_content
            
        return message.content