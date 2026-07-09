import json
from typing import Dict, Optional
import trafilatura

def smart_scrape(url: str, output_format: str = "markdown") -> Optional[Dict]:
    """
    使用 trafilatura 抓取任意新闻或博客网页，并提取核心正文与元数据。
    
    :param url: 目标网页的 URL
    :param output_format: 输出格式，支持 'markdown', 'txt', 'json', 'xml'
    :return: 包含元数据和正文的字典，抓取失败则返回 None
    """
    try:
        print(f"[🕷️ Trafilatura] 正在下载网页: {url}")
        # 1. 下载网页源码 (内置了基础的 User-Agent 伪装和重定向处理)
        downloaded = trafilatura.fetch_url(url)
        
        if downloaded is None:
            print(f"❌ 错误: 无法下载该网页内容 (可能是被反爬或链接失效): {url}")
            return None
            
        print(f"[✨ Trafilatura] 正在提取核心正文...")
        
        # 2. 根据大模型的需求，配置提取参数
        # trafilatura 从较新版本开始，提取 Markdown 可以直接通过指定格式或配置项完成
        # 这里为了稳妥和兼容性，我们提取最丰富的结构数据，并统一支持转为大模型最爱读的格式
        
        # 提取核心数据（排除页眉页脚导航，保留表格，去除评论）
        if output_format == "markdown":
            # 提取为带基本格式的文本
            content = trafilatura.extract(
                downloaded, 
                include_formatting=True,  # 保留加粗、标题等基础格式
                include_tables=True,      # 提取表格内容
                include_comments=False    # 去除无关的网民评论
            )
        elif output_format == "json":
            # 直接输出带有元数据的标准 JSON 字符串
            json_raw = trafilatura.extract(downloaded, output_format="json", with_metadata=True)
            return json.loads(json_raw) if json_raw else None
        else:
            # 纯文本纯净模式
            content = trafilatura.extract(downloaded, include_formatting=False)

        # 3. 提取网页元数据 (标题、发布时间、作者等)
        # 用 bare_extraction 可以拿到一个结构化文档对象，方便扣出元数据
        doc_structure = trafilatura.bare_extraction(downloaded)
        
        metadata = {
            "title": getattr(doc_structure, "title", "未知标题"),
            "author": getattr(doc_structure, "author", "未知作者"),
            "date": getattr(doc_structure, "date", "未知时间"),
            "sitename": getattr(doc_structure, "sitename", "未知网站"),
            "url": url,
            "content": content if content else "（未能提取到有效正文）"
        }
        
        return metadata

    except Exception as e:
        print(f"💥 抓取过程中发生异常: {str(e)}")
        return None

# ==========================================
# 测试运行
# ==========================================
if __name__ == "__main__":
    # 找一个标准的新闻或博客链接进行测试
    test_url = "https://www.qbitai.com/2026/07/445229.html"
    
    result = smart_scrape(test_url, output_format="markdown")
    
    if result:
        print("\n================ 抓取结果 ================")
        print(f"📰 新闻标题: {result['title']}")
        print(f"📅 发布日期: {result['date']}")
        print(f"🌐 来源网站: {result['sitename']}")
        print("---------------- 正文 ----------------")
        # 打印前 500 个字看看效果
        print(result['content'])
        print("==========================================")