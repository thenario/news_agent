import requests
from bs4 import BeautifulSoup
import json
import time
import random

class QbitaiScraper:
    def __init__(self):
        # 使用 HAR 文件中提供的真实请求头，伪装成正常浏览器
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36 Edg/150.0.0.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "DNT": "1"
        }
        # 使用 Session 可以自动保持 Cookie，对付基础防爬更稳定
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def scrape_article(self, url):
        """
        爬取指定的量子位新闻详情页
        """
        print(f"正在抓取: {url}")
        try:
            # 随机休眠 1-3 秒，防止请求过快被封 IP
            time.sleep(random.uniform(1, 3))
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            # 量子位网页编码为 UTF-8
            response.encoding = 'utf-8'
            html = response.text
            
            return self.parse_html(html, url)
            
        except Exception as e:
            print(f"抓取失败 {url}: {e}")
            return None

    def parse_html(self, html, url):
        """
        解析 HTML，提取目标数据
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        # 所有的文章主体信息都在 <div class="article"> 中
        article_div = soup.find('div', class_='article')
        if not article_div:
            print("未找到文章主体结构，可能页面结构已更改或遇到反爬验证。")
            return None

        # 1. 提取标题
        # 页面中第一个 h1 是文章标题（正文里可能也有h1做小标题，所以用 find 只取第一个）
        title_node = article_div.find('h1')
        title = title_node.get_text(strip=True) if title_node else "无标题"

        # 2. 提取元信息（时间、作者、来源）
        info_div = article_div.find('div', class_='article_info')
        author, publish_date, publish_time, source = "", "", "", ""
        if info_div:
            author_node = info_div.find('span', class_='author')
            author = author_node.get_text(strip=True).replace('由', '').replace('发布', '').strip() if author_node else ""
            
            date_node = info_div.find('span', class_='date')
            publish_date = date_node.get_text(strip=True) if date_node else ""
            
            time_node = info_div.find('span', class_='time')
            publish_time = time_node.get_text(strip=True) if time_node else ""
            
            source_node = info_div.find('span', class_='from')
            source = source_node.get_text(strip=True).replace('来源：', '').strip() if source_node else ""

        # 3. 提取摘要
        zhaiyao_div = article_div.find('div', class_='zhaiyao')
        summary = zhaiyao_div.get_text(strip=True) if zhaiyao_div else ""

        # 4. 提取正文并进行纯净度过滤
        # 为了只保留正文，我们需要从 article_div 中剔除掉标题、元信息、摘要以及底部的版权声明
        if title_node: title_node.decompose()
        if info_div: info_div.decompose()
        if zhaiyao_div: zhaiyao_div.decompose()
        
        # 剔除底部的版权声明： <div class="line_font">...版权所有...</div>
        copyright_div = article_div.find('div', class_='line_font')
        if copyright_div: copyright_div.decompose()

        # 提取正文文本，保留段落之间的换行
        # 使用 stripped_strings 可以直接获取所有过滤掉 HTML 标签后的纯文本块
        content_lines = list(article_div.stripped_strings)
        content = '\n'.join(content_lines)

        # 组装数据
        article_data = {
            "url": url,
            "title": title,
            "author": author,
            "publish_time": f"{publish_date} {publish_time}".strip(),
            "source": source,
            "summary": summary,
            "content": content
        }
        return article_data


if __name__ == "__main__":
    scraper = QbitaiScraper()
    
    # 填入你想要爬取的量子位文章 URL
    test_url = "https://www.qbitai.com/2026/07/445067.html"
    
    data = scraper.scrape_article(test_url)
    if data:
        print("\n--- 抓取成功 ---")
        print(f"【标题】: {data['title']}")
        print(f"【作者】: {data['author']}")
        print(f"【时间】: {data['publish_time']}")
        print(f"【来源】: {data['source']}")
        print(f"【摘要】: {data['summary']}")
        print("-" * 20)
        print("【正文预览】")
        print(data['content'])
        
        # 也可以保存为 JSON 文件
        # with open("article.json", "w", encoding="utf-8") as f:
        #     json.dump(data, f, ensure_ascii=False, indent=4)