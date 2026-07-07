import pytest
import asyncio
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.collector.models import NewsItem, CrawlTask, NewsSource
from src.collector.parsers.base_parser import NewsParser
from src.collector.parsers.sina_parser import SinaParser
from src.collector.parsers.rss_parser import RSSParser
from src.collector.deduplicator.fingerprint import generate_url_fingerprint, generate_content_fingerprint
from src.collector.deduplicator.memory_bloom_filter import MemoryBloomFilter
from src.collector.storage.sqlite_storage import SQLiteStorage
from src.collector.downloader.ua_pool import UAPool


class TestNewsItemModel:
    """NewsItem模型测试"""
    
    def test_news_item_creation(self):
        item = NewsItem(
            id="test123",
            title="Test Title",
            content="Test content",
            source="Test Source",
            url="https://example.com/test",
            published_at=datetime(2026, 7, 7, 10, 30),
            category="technology",
            author="Test Author",
            tags=["AI", "Tech"],
        )
        
        assert item.id == "test123"
        assert item.title == "Test Title"
        assert item.content == "Test content"
        assert item.source == "Test Source"
        assert item.url == "https://example.com/test"
        assert item.category == "technology"
        assert item.author == "Test Author"
        assert item.tags == ["AI", "Tech"]
    
    def test_news_item_to_dict(self):
        item = NewsItem(
            id="test123",
            title="Test Title",
            content="Test Content",
            source="Test Source",
            url="https://example.com/test",
        )
        
        data = item.to_dict()
        assert data["id"] == "test123"
        assert data["title"] == "Test Title"
        assert "crawl_time" in data


class TestNewsSourceModel:
    """NewsSource模型测试"""
    
    def test_news_source_creation(self):
        source = NewsSource(
            name="Test Source",
            type="website",
            url="https://example.com",
            parser="test",
            category="general",
            interval=30,
            enabled=True,
        )
        
        assert source.name == "Test Source"
        assert source.type == "website"
        assert source.url == "https://example.com"
        assert source.parser == "test"
        assert source.interval == 30
        assert source.enabled is True


class TestUAPool:
    """User-Agent池测试"""
    
    def test_get_random_ua(self):
        ua = UAPool.get_random_ua()
        assert isinstance(ua, str)
        assert len(ua) > 0
    
    def test_get_random_headers(self):
        headers = UAPool.get_random_headers()
        assert "User-Agent" in headers
        assert "Accept" in headers
        assert "Accept-Language" in headers
    
    def test_get_random_headers_with_referer(self):
        headers = UAPool.get_random_headers(referer="https://example.com")
        assert headers["Referer"] == "https://example.com"


class TestFingerprint:
    """指纹生成测试"""
    
    def test_url_fingerprint(self):
        url1 = "https://news.sina.com.cn/doc-xxx"
        url2 = "https://news.sina.com.cn/doc-xxx?from=abc"
        
        fp1 = generate_url_fingerprint(url1)
        fp2 = generate_url_fingerprint(url2)
        
        assert isinstance(fp1, str)
        assert len(fp1) == 32
        assert fp1 == fp2
    
    def test_content_fingerprint(self):
        content1 = "Hello World"
        content2 = "  Hello   World  "
        
        fp1 = generate_content_fingerprint(content1)
        fp2 = generate_content_fingerprint(content2)
        
        assert isinstance(fp1, str)
        assert len(fp1) == 32
        assert fp1 == fp2


class TestMemoryBloomFilter:
    """内存布隆过滤器测试"""
    
    def test_filter(self):
        bf = MemoryBloomFilter()
        
        assert not bf.contains("test")
        
        bf.add("test")
        assert bf.contains("test")
        
        assert not bf.contains("other")
    
    def test_is_duplicate(self):
        bf = MemoryBloomFilter()
        
        assert not bf.is_duplicate("http://example.com")
        
        bf.mark_processed("http://example.com")
        assert bf.is_duplicate("http://example.com")


class TestSQLiteStorage:
    """SQLite存储测试"""
    
    def test_save_and_get_news(self):
        storage = SQLiteStorage("sqlite:///:memory:")
        
        item = NewsItem(
            id="test123",
            title="Test Title",
            content="Test content",
            source="Test Source",
            url="https://example.com/test",
        )
        
        storage.save_news_item(item)
        
        retrieved = storage.get_news_by_url("https://example.com/test")
        assert retrieved is not None
        assert retrieved.title == "Test Title"
    
    def test_check_duplicate(self):
        storage = SQLiteStorage("sqlite:///:memory:")
        
        item = NewsItem(
            id="test456",
            title="Test",
            content="Test",
            source="Test",
            url="https://example.com/test2",
        )
        
        assert not storage.check_duplicate("https://example.com/test2")
        
        storage.save_news_item(item)
        
        assert storage.check_duplicate("https://example.com/test2")
    
    def test_get_latest_news(self):
        storage = SQLiteStorage("sqlite:///:memory:")
        
        for i in range(3):
            item = NewsItem(
                id=f"test{i}",
                title=f"Test {i}",
                content=f"Content {i}",
                source="Test",
                url=f"https://example.com/test{i}",
            )
            storage.save_news_item(item)
        
        news = storage.get_latest_news(2)
        assert len(news) == 2


class TestSinaParser:
    """新浪新闻解析器测试"""
    
    @pytest.mark.asyncio
    async def test_parse_list(self):
        html = """
        <html>
            <body>
                <div class="news-item">
                    <h2><a href="https://news.sina.com.cn/doc-xxx">Test News</a></h2>
                </div>
            </body>
        </html>
        """
        
        parser = SinaParser()
        urls = await parser.parse_list(html)
        
        assert len(urls) == 1
        assert "doc-xxx" in urls[0]
    
    @pytest.mark.asyncio
    async def test_parse_detail(self):
        html = """
        <html>
            <body>
                <h1 class="title">Test Title</h1>
                <div class="article-body">Test content here</div>
                <span class="date">2026年07月07日 10:30</span>
            </body>
        </html>
        """
        
        parser = SinaParser()
        item = await parser.parse_detail(html, "https://news.sina.com.cn/doc-xxx")
        
        assert item.title == "Test Title"
        assert item.content == "Test content here"
        assert item.published_at is not None
        assert item.published_at.year == 2026


class TestRSSParser:
    """RSS解析器测试"""
    
    @pytest.mark.asyncio
    async def test_parse_list(self):
        xml_content = """
        <rss version="2.0">
            <channel>
                <item><link>https://example.com/1</link></item>
                <item><link>https://example.com/2</link></item>
            </channel>
        </rss>
        """
        
        parser = RSSParser()
        urls = await parser.parse_list(xml_content)
        
        assert len(urls) == 2
        assert "https://example.com/1" in urls
    
    @pytest.mark.asyncio
    async def test_parse_detail(self):
        xml_content = """
        <rss version="2.0">
            <channel>
                <item>
                    <title>RSS Test Title</title>
                    <description>RSS Test Content</description>
                    <link>https://example.com/rss</link>
                    <pubDate>Mon, 07 Jul 2026 10:30:00 GMT</pubDate>
                </item>
            </channel>
        </rss>
        """
        
        parser = RSSParser()
        item = await parser.parse_detail(xml_content, "https://example.com/rss")
        
        assert item.title == "RSS Test Title"
        assert "RSS Test Content" in item.content
        assert item.published_at is not None


class TestBaseParser:
    """解析器基类测试"""
    
    def test_clean_text(self):
        parser = NewsParser.__subclasses__()[0]()
        
        text = "  Hello   World  \n\n  Test  "
        cleaned = parser.clean_text(text)
        
        assert cleaned == "Hello World Test"
    
    def test_generate_id(self):
        parser = NewsParser.__subclasses__()[0]()
        
        url = "https://example.com/test"
        id_val = parser.generate_id(url)
        
        assert isinstance(id_val, str)
        assert len(id_val) == 32
    
    def test_parse_datetime(self):
        parser = NewsParser.__subclasses__()[0]()
        
        dt = parser.parse_datetime("2026年07月07日 10:30")
        assert dt is not None
        assert dt.year == 2026
        assert dt.month == 7
        assert dt.day == 7
        
        dt2 = parser.parse_datetime("2026-07-07 10:30:00")
        assert dt2 is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
