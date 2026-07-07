import asyncio
import json
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from openai import AsyncOpenAI
import os
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# ⚙️ 环境配置区
# ==========================================
# 默认配置为本地模型接口 (例如 Ollama)，你可以换成任何兼容 OpenAI SDK 的服务
LLM_BASE_URL = os.getenv("BASE_URL")
LLM_API_KEY = os.getenv("DEEPSEEK_KEY")# 本地测试随便填
LLM_MODEL = os.getenv("MODEL_NAME")  # 替换为你实际运行的模型名称，如 qwen2.5, deepseek-coder 等

client = AsyncOpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

async def test_crawl(url: str) -> str:
    """阶段一：执行网页抓取"""
    print(f"\n🕷️ [1/2] 启动 Crawl4ai 抓取页面...")
    
    browser_config = BrowserConfig(headless=True)
    
    # 核心防错策略：
    # 1. 保持参数干净，避免传入不支持的旧版 markdown 转换参数导致报错。
    # 2. 使用 networkidle 应对反爬和动态渲染引起的 minimal_text 问题。
    run_config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        wait_until="networkidle", # 关键：等待网络请求平息，确保内容加载完毕
        page_timeout=30000,
        word_count_threshold=20
    )

    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(url=url, config=run_config)
        
        if not result.success:
            print(f"❌ 爬取失败 | 状态码: {result.status_code} | 错误信息: {result.error_message}")
            return ""
            
        print(f"✅ 爬取成功！获取到 Markdown 数据，长度: {len(result.markdown)} 字符")
        # 可以在这里取消注释以查看原始爬取结果
        # print("预览前 500 字符:\n", result.markdown[:500])
        return result.markdown

async def test_extract(raw_text: str) -> dict:
    """阶段二：调用 LLM 提取纯净正文"""
    if not raw_text:
        return {}
        
    print(f"\n🧠 [2/2] 调用大模型提取正文 (当前模型: {LLM_MODEL})...")
    
    system_prompt = """
    你是一个专业的新闻数据清洗 Agent。
    你的任务是从用户提供的网页 Markdown 中精准提取新闻内容。
    
    必须以严格的 JSON 格式输出，包含以下三个字段：
    - title: 新闻标题
    - publish_date: 发布时间（如果没有则填 "Unknown"）
    - content: 纯净的新闻正文全文（剔除所有广告、导航面包屑、记者邮箱、相关阅读等无关元素）
    """
    
    try:
        response = await client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                # 截断输入，防止超出模型的上下文 Token 限制
                {"role": "user", "content": f"请清洗以下网页内容：\n\n{raw_text[:8000]}"}
            ],
            response_format={ "type": "json_object" }, 
            temperature=0.1 # 极低的温度保证输出的确定性
        )
        
        result_text = response.choices[0].message.content
        return json.loads(result_text)
        
    except json.JSONDecodeError:
        print("❌ 解析失败：模型输出的不是合法的 JSON 格式。")
        print(f"模型原始输出预览:\n{result_text}")
        return {}
    except Exception as e:
        print(f"❌ 请求 LLM 发生异常: {str(e)}")
        return {}

async def main():
    print("="*50)
    print("🚀 新闻爬虫流水线测试工具")
    print("="*50)
    
    url = input("\n请输入要测试的新闻 URL (例如某篇官方媒体的报道): ").strip()
    if not url:
        print("未输入 URL，程序退出。")
        return

    # 执行阶段一
    markdown_content = await test_crawl(url)
    
    # 执行阶段二
    if markdown_content:
        clean_data = await test_extract(markdown_content)
        
        if clean_data:
            print("\n" + "="*50)
            print("🎉 最终结构化提取结果:")
            print("="*50)
            print(json.dumps(clean_data, indent=2, ensure_ascii=False))
        else:
            print("\n⚠️ 提取阶段未返回有效数据。")

if __name__ == "__main__":
    # Windows 下如果遇到 asyncio 报错，可以加上这行：
    # asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())