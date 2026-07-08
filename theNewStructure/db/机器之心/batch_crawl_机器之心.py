"""批量爬取机器之心文章。
策略：从今天往前枚举日期，用单个浏览器实例检查并爬取。
"""
import sys
# 修复 Windows GBK 终端编码问题
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore

import asyncio
import json
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

OUTPUT_DIR = Path(__file__).parent / "crawled"
OUTPUT_DIR.mkdir(exist_ok=True)

TARGET_COUNT = 300
MAX_SEQ = 25
MAX_RETRIES = 2


def date_range_backwards(start_date: str, end_date: str = "2020-01-01"):
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    current = start
    while current >= end:
        yield current.strftime("%Y-%m-%d")
        current -= timedelta(days=1)


async def check_and_scrape(crawler: AsyncWebCrawler, url: str) -> dict | None:
    """检查URL是否为有效文章，如果是则爬取。"""
    config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        wait_until="networkidle",
        page_timeout=20000,
    )

    for attempt in range(MAX_RETRIES + 1):
        try:
            result = await crawler.arun(url=url, config=config)
            if not result.success:
                return None

            soup = BeautifulSoup(result.html, "html.parser")
            info_div = soup.select_one("div.detail__info")
            if not info_div:
                return None

            # 解析文章
            title_node = info_div.select_one(".detail__info-title")
            title = title_node.get_text(strip=True) if title_node else "无标题"

            author_node = info_div.select_one(".detail__info-author div")
            author = author_node.get_text(strip=True) if author_node else ""

            date_from_url = ""
            m = re.search(r"/articles/(\d{4}-\d{2}-\d{2})", url)
            if m:
                date_from_url = m.group(1)

            keywords_node = soup.find("meta", attrs={"name": "keywords"})
            tags = keywords_node["content"] if keywords_node and keywords_node.get("content") else ""

            body_div = info_div.select_one(".detail__info-body")
            content = body_div.get_text("\n", strip=True) if body_div else ""

            # 跳过没有实际内容的页面（空标题或空正文）
            if not title or title == "无标题" or not content:
                return None

            source_id_match = re.search(r"/articles/([\w-]+)", url)

            meta = {}
            if author:
                meta["author"] = author
            if tags:
                meta["tags"] = tags

            return {
                "id": None,
                "source_id": source_id_match.group(1) if source_id_match else None,
                "title": title,
                "content": content,
                "source": "机器之心",
                "url": url,
                "published_at": date_from_url,
                "fetched_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
                "category": None,
                "summary": None,
                "summary_model": None,
                "faithfulness_score": None,
                "diversity_rank": None,
                "content_hash": None,
                "title_fingerprint": None,
                "status": "raw",
                "metadata_json": json.dumps(meta, ensure_ascii=False) if meta else None,
                "created_at": None,
            }

        except Exception as e:
            if attempt < MAX_RETRIES:
                await asyncio.sleep(1)
                continue
            return None

    return None


async def main():
    print("=" * 60)
    print(f"机器之心批量爬取（目标：{TARGET_COUNT} 篇，序号 1-{MAX_SEQ}）")
    print(f"输出目录: {OUTPUT_DIR}")
    print("=" * 60)

    browser_config = BrowserConfig(headless=True, verbose=False)
    all_articles: list[dict] = []
    checked = 0
    start_time = time.time()

    async with AsyncWebCrawler(config=browser_config) as crawler:
        for date_str in date_range_backwards("2026-07-08"):
            if len(all_articles) >= TARGET_COUNT:
                break

            for seq in range(1, MAX_SEQ + 1):
                if len(all_articles) >= TARGET_COUNT:
                    break

                url = f"https://www.jiqizhixin.com/articles/{date_str}-{seq}"
                checked += 1

                article = await check_and_scrape(crawler, url)
                if article:
                    all_articles.append(article)
                    elapsed = time.time() - start_time
                    rate = len(all_articles) / (elapsed / 60) if elapsed > 0 else 0
                    print(f"  ✅ #{len(all_articles)} [{date_str}-{seq}] {article['title'][:50]}")
                    if checked % 10 == 0:
                        print(f"     ({checked}次检查, 已用{elapsed/60:.0f}分, {rate:.1f}篇/分)")

            # 每天检查完保存一次
            if all_articles:
                save_file = OUTPUT_DIR / f"progress_{len(all_articles)}.json"
                save_file.write_text(
                    json.dumps(all_articles, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )

    elapsed = time.time() - start_time
    final_file = OUTPUT_DIR / "all_articles.json"
    final_file.write_text(
        json.dumps(all_articles, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"\n{'=' * 60}")
    print(f"爬取完成!")
    print(f"  检查 URL: {checked}")
    print(f"  成功爬取: {len(all_articles)}")
    print(f"  耗时: {elapsed/60:.1f} 分钟")
    print(f"  保存: {final_file}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    asyncio.run(main())
