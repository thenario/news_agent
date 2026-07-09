"""机器之心（jiqizhixin.com）文章爬虫。

该站点有反爬保护，使用 crawl4ai（Playwright 浏览器）绕过。
"""
import json
import asyncio
import re
from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode


class JiqizhixinScraper:
    def __init__(self):
        self.browser_config = BrowserConfig(headless=True, verbose=False)

    async def scrape_article(self, url: str) -> dict | None:
        """爬取指定的机器之心文章。"""
        print(f"正在抓取: {url}")

        run_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            wait_until="networkidle",
            page_timeout=30000,
        )

        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)

        if not result.success:
            print(f"抓取失败: {url}")
            return None

        return self._parse_html(result.html, url)

    def _parse_html(self, html: str, url: str) -> dict | None:
        """解析 HTML，提取文章数据。"""
        soup = BeautifulSoup(html, "html.parser")

        # 文章主体
        info_div = soup.select_one("div.detail__info")
        if not info_div:
            print("未找到文章主体结构")
            return None

        # 1. 标题
        title_node = info_div.select_one(".detail__info-title")
        title = title_node.get_text(strip=True) if title_node else "无标题"

        # 2. 作者
        author_node = info_div.select_one(".detail__info-author div")
        author = author_node.get_text(strip=True) if author_node else ""

        # 3. 日期（页面显示的是相对时间，从 URL 提取精确日期）
        date_from_url = self._extract_date_from_url(url)

        # 4. 标签/关键词
        keywords_node = soup.find("meta", attrs={"name": "keywords"})
        tags = keywords_node["content"] if keywords_node and keywords_node.get("content") else ""

        # 5. 正文
        body_div = info_div.select_one(".detail__info-body")
        content = body_div.get_text("\n", strip=True) if body_div else ""

        # 6. 来源
        source = "机器之心"

        # 从 URL 提取 source_id，如 /articles/2026-07-07-12 → 2026-07-07-12
        source_id_match = re.search(r"/articles/([\w-]+)", url)

        return {
            "id": None,                              # 入库时自动生成 UUID
            "source_id": source_id_match.group(1) if source_id_match else None,
            "title": title,
            "content": content,
            "source": source,
            "url": url,
            "published_at": date_from_url,
            "fetched_at": None,                      # 入库时自动填充当前时间
            "category": None,
            "summary": None,
            "summary_model": None,
            "faithfulness_score": None,
            "diversity_rank": None,
            "content_hash": None,
            "title_fingerprint": None,
            "status": "raw",
            "metadata_json": json.dumps({"author": author, "tags": tags}, ensure_ascii=False) if author or tags else None,
            "created_at": None,                      # 入库时自动填充
        }

    @staticmethod
    def _extract_date_from_url(url: str) -> str:
        """从 URL 中提取日期，如 /articles/2026-07-07-12 → 2026-07-07"""
        match = re.search(r"/articles/(\d{4}-\d{2}-\d{2})", url)
        return match.group(1) if match else ""


if __name__ == "__main__":
    test_url = "https://www.jiqizhixin.com/articles/2026-07-07-12"

    scraper = JiqizhixinScraper()
    data = asyncio.run(scraper.scrape_article(test_url))

    if data:
        print(json.dumps(data, ensure_ascii=False, indent=2))
