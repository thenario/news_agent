import json
import re
import requests
from bs4 import BeautifulSoup
import sqlite3
import psycopg2  # 需要安装: pip install psycopg2-binary
import time
import random

class QbitaiScraper:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def scrape_article(self, url):
        """爬取并返回标准化的字典数据"""
        try:
            time.sleep(random.uniform(1, 2))
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            response.encoding = 'utf-8'
            return self._parse_html(response.text, url)
        except Exception as e:
            print(f"抓取失败 {url}: {e}")
            return None

    def _parse_html(self, html, url):
        """内部私有解析方法"""
        soup = BeautifulSoup(html, 'html.parser')
        article_div = soup.find('div', class_='article')
        if not article_div: return None

        # 提取逻辑（保持你原有的逻辑）
        title = article_div.find('h1').get_text(strip=True) if article_div.find('h1') else "无标题"
        info = article_div.find('div', class_='article_info')
        
        # 为了保持简洁，这里简化了节点提取，实际使用建议保留你的健壮性判断
        author = info.find('span', class_='author').get_text(strip=True) if info else ""
        date_str = info.find('span', class_='date').get_text(strip=True) if info else ""
        
        # 清理正文
        for tag in article_div.select('h1, .article_info, .zhaiyao, .line_font'):
            tag.decompose()
        
        content = '\n'.join([p.get_text(strip=True) for p in article_div.find_all('p')])

        # 从 URL 提取 source_id，如 /2026/07/445067.html → 445067
        source_id_match = re.search(r"/(\d+)\.html", url)
        author_clean = author.replace('由', '').replace('发布', '').strip()

        return {
            "id": None,                              # 入库时自动生成 UUID
            "source_id": source_id_match.group(1) if source_id_match else None,
            "title": title,
            "content": content,
            "source": "量子位",
            "url": url,
            "published_at": date_str,
            "fetched_at": None,                      # 入库时自动填充当前时间
            "category": None,
            "summary": None,
            "summary_model": None,
            "faithfulness_score": None,
            "diversity_rank": None,
            "content_hash": None,
            "title_fingerprint": None,
            "status": "raw",
            "metadata_json": json.dumps({"author": author_clean}, ensure_ascii=False) if author_clean else None,
            "created_at": None,                      # 入库时自动填充
        }

class DataStorage:
    """负责将数据存入数据库的通用类"""
    def __init__(self, db_type='sqlite', config=None):
        self.db_type = db_type
        self.config = config # 格式: {'dbname': '...', 'user': '...', ...}

    def save(self, data):
        if self.db_type == 'sqlite':
            self._save_to_sqlite(data)
        elif self.db_type == 'postgresql':
            self._save_to_postgres(data)

    def _save_to_sqlite(self, data):
        conn = sqlite3.connect("qbitai.db")
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS articles 
                          (url TEXT PRIMARY KEY, title TEXT, author TEXT, publish_time TEXT, content TEXT)''')
        cursor.execute("INSERT OR REPLACE INTO articles VALUES (:url, :title, :author, :publish_time, :content)", data)
        conn.commit()
        conn.close()

    def _save_to_postgres(self, data):
        conn = psycopg2.connect(**self.config)
        # 类似 SQLite 的 INSERT 操作...
        conn.close()

# --- 调用方式 ---
if __name__ == "__main__":
    scraper = QbitaiScraper()

    article_url = "https://www.qbitai.com/2026/07/445067.html"
    article_data = scraper.scrape_article(article_url)

    if article_data:
        print(json.dumps(article_data, ensure_ascii=False, indent=2))