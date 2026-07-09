from __future__ import annotations

import asyncio
import json
import os
import re
import uuid
import urllib.parse
from datetime import datetime
from typing import Any


# 公开接口

def search_latest_news(keyword: str, count: int = 5) -> str:

    print(f"[工具执行]: 正在搜索 '{keyword}' 相关新闻 (最多 {count} 条)")

    articles: list[dict[str, Any]] = []

    # ---- 方法 1: crawl4ai（主路径，支持 JS 渲染） ----
    try:
        articles = _search_with_crawl4ai(keyword, count)
        if articles:
            print(f"[搜索] crawl4ai 返回 {len(articles)} 条结果")
    except Exception as e:
        print(f"[搜索] crawl4ai 搜索失败: {e}")

    # ---- 方法 2: requests + HTML 解析（降级路径） ----
    if not articles:
        try:
            articles = _search_with_requests(keyword, count)
            if articles:
                print(f"[搜索] requests 返回 {len(articles)} 条结果")
        except Exception as e:
            print(f"[搜索] requests 搜索失败: {e}")

    if not articles:
        print(f"[搜索警告] 未能获取 '{keyword}' 的新闻结果，请检查网络连接")

    return json.dumps(articles, ensure_ascii=False)


# crawl4ai 搜索

def _search_with_crawl4ai(keyword: str, count: int) -> list[dict[str, Any]]:
    """使用 crawl4ai 爬取 Bing 新闻搜索结果"""
    from crawl4ai import AsyncWebCrawler

    async def _crawl() -> list[dict[str, Any]]:
        encoded = urllib.parse.quote(keyword)
        url = (
            f"https://www.bing.com/news/search"
            f"?q={encoded}&qft=interval%3d7&form=PTFNR"
        )
        async with AsyncWebCrawler(verbose=False) as crawler:
            result = await crawler.arun(url=url)
            if result and result.markdown:
                return _parse_markdown(result.markdown, keyword, count)
        return []

    return _run_async(_crawl())


# requests 降级搜索

def _search_with_requests(keyword: str, count: int) -> list[dict[str, Any]]:
    """使用 requests 直接请求 Bing 新闻搜索页"""
    import requests

    encoded = urllib.parse.quote(keyword)
    url = (
        f"https://www.bing.com/news/search"
        f"?q={encoded}&qft=interval%3d7&form=PTFNR"
    )
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    return _parse_html(resp.text, keyword, count)

# Markdown 解析（crawl4ai 输出）

def _parse_markdown(
    markdown: str, keyword: str, count: int
) -> list[dict[str, Any]]:

    articles: list[dict[str, Any]] = []

    # 匹配 markdown 链接: [title](url)
    link_pattern = re.compile(r"\[(.+?)\]\((https?://[^)\s]+)\)")

    lines = markdown.split("\n")
    pending_title: str | None = None
    pending_url: str | None = None

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue

        m = link_pattern.search(line)
        if m:
            # 如果上一条还没保存，先保存
            if pending_title and pending_url:
                articles.append(
                    _make_article(pending_title, pending_url, "", keyword)
                )
                if len(articles) >= count:
                    return articles

            pending_title = m.group(1).strip()
            pending_url = m.group(2).strip()

            # 尝试从同一行或下一行提取摘要
            rest_of_line = line[m.end() :].strip().lstrip("-").strip()
            snippet = rest_of_line if len(rest_of_line) > 15 else ""

            # 看下一行是否是摘要
            if not snippet and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if next_line and not link_pattern.search(next_line):
                    snippet = next_line

            if snippet:
                articles.append(
                    _make_article(pending_title, pending_url, snippet, keyword)
                )
                pending_title = None
                pending_url = None
                if len(articles) >= count:
                    return articles

    # 收尾
    if pending_title and pending_url:
        articles.append(_make_article(pending_title, pending_url, "", keyword))

    return articles[:count]


# HTML 解析（requests 降级路径）

def _parse_html(
    html: str, keyword: str, count: int
) -> list[dict[str, Any]]:
    """从 Bing 新闻 HTML 中提取新闻条目"""
    articles: list[dict[str, Any]] = []

    # Bing 新闻卡片标题链接
    title_pattern = re.compile(
        r'<a[^>]*class="[^"]*title[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        re.DOTALL,
    )
    # 摘要
    snippet_pattern = re.compile(
        r'<div[^>]*class="[^"]*snippet[^"]*"[^>]*>(.*?)</div>',
        re.DOTALL,
    )

    # 先找所有标题
    titles = list(title_pattern.finditer(html))

    for idx, tm in enumerate(titles):
        if len(articles) >= count:
            break

        url = tm.group(1)
        title = _strip_tags(tm.group(2)).strip()

        if not title or not url.startswith("http"):
            continue

        # 在标题之后搜索最近的摘要
        snippet = ""
        remaining = html[tm.end() : tm.end() + 2000]
        sm = snippet_pattern.search(remaining)
        if sm:
            snippet = _strip_tags(sm.group(1)).strip()

        articles.append(_make_article(title, url, snippet, keyword))

    return articles[:count]


# 辅助函数

def _make_article(
    title: str,
    url: str,
    snippet: str,
    keyword: str,
) -> dict[str, Any]:
    """构造统一的 Article 字典"""
    source = _guess_source(url)
    return {
        "id": str(uuid.uuid4()),
        "title": title,
        "content": snippet or title,
        "source": source,
        "url": url,
        "published_at": datetime.now().strftime("%Y-%m-%d"),
        "category": "科技",
        "summary": snippet[:150] if snippet else None,
        "faithfulness_score": None,
        "diversity_rank": None,
    }


def _guess_source(url: str) -> str:
    """从 URL 推断来源名称"""
    domain_map = {
        "36kr.com": "36氪",
        "jiqizhixin.com": "机器之心",
        "tech.sina.com.cn": "新浪科技",
        "tech.qq.com": "腾讯科技",
        "ithome.com": "IT之家",
        "cnbeta.com": "cnBeta",
        "sohu.com": "搜狐科技",
        "baijiahao.baidu.com": "百家号",
        "zhihu.com": "知乎",
        "weixin.qq.com": "微信公众号",
        "github.com": "GitHub",
        "arxiv.org": "arXiv",
        "huxiu.com": "虎嗅",
        "geekpark.net": "极客公园",
        "ai.qq.com": "腾讯AI",
        "bing.com": "Bing News",
    }
    try:
        host = url.split("//")[1].split("/")[0].lower()
        # 去掉 www. 前缀
        host = host.lstrip("www.")
        for domain, name in domain_map.items():
            if domain in host:
                return name
        # 兜底：取域名主体
        parts = host.split(".")
        return parts[0].capitalize() if parts else "未知来源"
    except (IndexError, ValueError):
        return "未知来源"


def _strip_tags(html: str) -> str:
    """简单去除 HTML 标签"""
    return re.sub(r"<[^>]+>", "", html).strip()


def _run_async(coro):
    """
    安全运行 async 函数：兼容已有事件循环（如 Jupyter / FastAPI）
    和无事件循环的普通脚本。
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # 已有运行中的事件循环（FastAPI / Jupyter 场景）
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, coro)
            return future.result()
    else:
        return asyncio.run(coro)


# 工具 Schema（供 LLM function-calling 使用）

news_tool_schema = {
    "type": "function",
    "function": {
        "name": "search_latest_news",
        "description": "搜索特定关键词的最新新闻资讯，返回包含标题、来源、摘要的文章列表",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "要搜索的关键词或主题",
                },
                "count": {
                    "type": "integer",
                    "description": "要返回的新闻数量，默认5",
                },
            },
            "required": ["keyword"],
        },
    },
}