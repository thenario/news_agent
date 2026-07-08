import requests
from bs4 import BeautifulSoup
import re
import time
import json  # 引入 json 模块

# 1. 初始化存储 URL 的列表
urls_list = []
max_pages = 15  # 爬取前 15 页，约可获得 300 篇上下

# 2. 定义量子位文章 URL 的正则表达式
pattern = re.compile(r'^https://www\.qbitai\.com/\d{4}/\d{2}/\d+\.html$')

print("开始精准抓取量子位文章 URL...")

# 3. 循环爬取多页
for page in range(1, max_pages + 1):
    url = f"https://www.qbitai.com/page/{page}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            links = soup.find_all('a')
            page_urls_count = 0
            
            for link in links:
                href = link.get('href')
                if href:
                    # 去除 URL 末尾可能携带的空格或参数
                    href = href.strip().split('?')[0]
                    
                    # 使用正则进行精准匹配
                    if pattern.match(href):
                        if href not in urls_list:
                            urls_list.append(href)
                            page_urls_count += 1
                        
            print(f"第 {page} 页抓取完成，本页过滤出 {page_urls_count} 个标准文章页，累计总数: {len(urls_list)}")
        else:
            print(f"第 {page} 页请求失败，状态码: {response.status_code}")
    except Exception as e:
        print(f"请求第 {page} 页时发生错误: {e}")
        
    # 礼貌爬取，设置 1 秒延迟
    time.sleep(1)

print(f"\n抓取结束！共获取到 {len(urls_list)} 个符合格式的 URL。")

# 4. 以标准数组/JSON格式写入“量子云文章网址.txt”
file_name = "量子云文章网址.txt"

with open(file_name, "w", encoding="utf-8") as f:
    # ensure_ascii=False 保证中文字符不被转义（虽然这里都是英文URL，但加上是好习惯）
    # indent=4 可以让数组换行美化排列，如果你想让它挤在同一行，可以去掉 indent=4
    json.dump(urls_list, f, ensure_ascii=False, indent=4)

print(f"成功将 URL 数组存入文件：{file_name}")