import pytest
from typing import List
from src.tools.news_processor import (
    dedup_articles_tool,
    cluster_articles_tool,
    deduplicate_by_url,
    deduplicate_by_title,
    deduplicate_by_content,
    cluster_by_category,
    cluster_by_tfidf,
)


def create_mock_articles() -> List[dict]:
    return [
        {
            "id": "1",
            "title": "台风美莎克登陆海南",
            "content": "今年第10号台风美莎克已于今日凌晨登陆海南，带来强降雨和大风天气。海南省气象局发布台风橙色预警，提醒市民做好防范准备。",
            "source": "新浪新闻",
            "url": "https://news.sina.com.cn/typhoon1",
            "published_at": "2026-07-08",
            "category": "weather",
        },
        {
            "id": "2",
            "title": "台风美莎克登陆海南",
            "content": "今年第10号台风美莎克已于今日凌晨登陆海南，带来强降雨和大风天气。海南省气象局发布台风橙色预警，提醒市民做好防范准备。",
            "source": "网易新闻",
            "url": "https://news.sina.com.cn/typhoon1",
            "published_at": "2026-07-08",
            "category": "weather",
        },
        {
            "id": "3",
            "title": "台风美莎克影响海南",
            "content": "第10号台风美莎克今日登陆，海南多地出现暴雨，部分地区积水严重。",
            "source": "腾讯新闻",
            "url": "https://news.qq.com/typhoon2",
            "published_at": "2026-07-08",
            "category": "weather",
        },
        {
            "id": "4",
            "title": "阿根廷3-2绝杀埃及",
            "content": "世界杯八分之一淘汰赛，阿根廷对阵埃及，梅西带领球队在最后时刻完成绝杀，以3-2晋级八强。",
            "source": "新浪新闻",
            "url": "https://sports.sina.com.cn/worldcup1",
            "published_at": "2026-07-08",
            "category": "sports",
        },
        {
            "id": "5",
            "title": "阿根廷击败埃及晋级",
            "content": "阿根廷在世界杯比赛中击败埃及，成功晋级八强，梅西表现出色。",
            "source": "网易新闻",
            "url": "https://sports.163.com/worldcup2",
            "published_at": "2026-07-08",
            "category": "sports",
        },
        {
            "id": "6",
            "title": "央行宣布降息",
            "content": "中国人民银行宣布下调存款准备金率0.5个百分点，这是今年第三次降息，旨在促进经济增长。",
            "source": "财经新闻",
            "url": "https://finance.sina.com.cn/rate1",
            "published_at": "2026-07-08",
            "category": "finance",
        },
        {
            "id": "7",
            "title": "央行降息利好股市",
            "content": "央行宣布降息后，A股市场高开高走，各大指数全线上涨。",
            "source": "证券时报",
            "url": "https://finance.eastmoney.com/stock1",
            "published_at": "2026-07-08",
            "category": "finance",
        },
        {
            "id": "8",
            "title": "科技公司发布新产品",
            "content": "某科技巨头今日发布全新智能手机，搭载最新处理器和摄像头技术，引发市场关注。",
            "source": "科技日报",
            "url": "https://tech.sina.com.cn/product1",
            "published_at": "2026-07-08",
            "category": "technology",
        },
        {
            "id": "9",
            "title": "人工智能技术突破",
            "content": "最新研究显示，人工智能在自然语言处理领域取得重大突破，模型性能大幅提升。",
            "source": "科学网",
            "url": "https://tech.qq.com/ai1",
            "published_at": "2026-07-08",
            "category": "technology",
        },
        {
            "id": "10",
            "title": "中美贸易谈判进展",
            "content": "中美新一轮贸易谈判今日举行，双方就多项议题进行了深入讨论，取得积极进展。",
            "source": "国际新闻",
            "url": "https://news.sina.com.cn/international1",
            "published_at": "2026-07-08",
            "category": "international",
        },
    ]


class TestDedupArticles:
    def test_dedup_by_url(self):
        articles = create_mock_articles()
        result = deduplicate_by_url(articles)
        
        assert len(result) == 9
        assert result[0]["id"] == "1"
        assert result[1]["id"] == "3"

    def test_dedup_tool_url_method(self):
        articles = create_mock_articles()
        result = dedup_articles_tool(articles, method="url")
        
        assert "articles" in result
        assert "removed_count" in result
        assert result["removed_count"] == 1
        assert len(result["articles"]) == 9

    def test_dedup_tool_title_method(self):
        articles = create_mock_articles()
        result = dedup_articles_tool(articles, method="title", threshold=0.8)
        
        assert result["removed_count"] >= 0
        assert len(result["articles"]) <= 10

    def test_dedup_tool_content_method(self):
        articles = create_mock_articles()
        result = dedup_articles_tool(articles, method="content", threshold=0.7)
        
        assert result["removed_count"] >= 0
        assert len(result["articles"]) <= 10

    def test_dedup_tool_all_method(self):
        articles = create_mock_articles()
        result = dedup_articles_tool(articles, method="all")
        
        assert result["method"] == "all"
        assert result["removed_count"] >= 0
        assert len(result["articles"]) <= 10

    def test_dedup_empty_articles(self):
        result = dedup_articles_tool([])
        
        assert result["articles"] == []
        assert result["removed_count"] == 0

    def test_dedup_invalid_method(self):
        articles = create_mock_articles()
        
        with pytest.raises(ValueError):
            dedup_articles_tool(articles, method="invalid")

    def test_dedup_title_threshold(self):
        articles = [
            {"id": "1", "title": "测试文章标题", "content": "内容1"},
            {"id": "2", "title": "测试文章标题", "content": "内容2"},
            {"id": "3", "title": "完全不同的标题", "content": "内容3"},
        ]
        
        result_high = dedup_articles_tool(articles, method="title", threshold=0.9)
        result_low = dedup_articles_tool(articles, method="title", threshold=0.5)
        
        assert len(result_high["articles"]) >= len(result_low["articles"])


class TestClusterArticles:
    def test_cluster_by_category(self):
        articles = create_mock_articles()
        clusters = cluster_by_category(articles)
        
        assert "weather" in clusters
        assert "sports" in clusters
        assert "finance" in clusters
        assert "technology" in clusters
        assert "international" in clusters
        
        assert len(clusters["weather"]) == 3
        assert len(clusters["sports"]) == 2
        assert len(clusters["finance"]) == 2
        assert len(clusters["technology"]) == 2
        assert len(clusters["international"]) == 1

    def test_cluster_tool_category_method(self):
        articles = create_mock_articles()
        result = cluster_articles_tool(articles, method="category")
        
        assert "clusters" in result
        assert "cluster_count" in result
        assert result["cluster_count"] == 5
        assert result["total_articles"] == 10

    def test_cluster_tool_tfidf_method(self):
        articles = create_mock_articles()
        result = cluster_articles_tool(articles, method="tfidf", num_clusters=3)
        
        assert "clusters" in result
        assert result["cluster_count"] > 0
        assert result["total_articles"] == 10

    def test_cluster_tool_hybrid_method(self):
        articles = create_mock_articles()
        result = cluster_articles_tool(articles, method="hybrid")
        
        assert "clusters" in result
        assert result["cluster_count"] > 0

    def test_cluster_empty_articles(self):
        result = cluster_articles_tool([])
        
        assert result["clusters"] == {}
        assert result["cluster_count"] == 0

    def test_cluster_invalid_method(self):
        articles = create_mock_articles()
        
        with pytest.raises(ValueError):
            cluster_articles_tool(articles, method="invalid")

    def test_cluster_tfidf_threshold(self):
        articles = create_mock_articles()
        result_high = cluster_articles_tool(articles, method="tfidf", threshold=0.8)
        result_low = cluster_articles_tool(articles, method="tfidf", threshold=0.3)
        
        assert result_high["cluster_count"] >= result_low["cluster_count"]


class TestIntegration:
    def test_dedup_and_cluster_pipeline(self):
        articles = create_mock_articles()
        
        dedup_result = dedup_articles_tool(articles, method="all")
        cluster_result = cluster_articles_tool(dedup_result["articles"], method="category")
        
        assert len(cluster_result["clusters"]) == 5
        assert cluster_result["total_articles"] == len(dedup_result["articles"])

    def test_real_world_scenario(self):
        articles = create_mock_articles()
        
        result = dedup_articles_tool(articles, method="all")
        
        assert result["original_count"] == 10
        assert result["removed_count"] >= 0
        assert len(result["articles"]) <= 10
        
        cluster_result = cluster_articles_tool(result["articles"], method="tfidf", num_clusters=5)
        
        assert cluster_result["cluster_count"] <= 5
        assert cluster_result["total_articles"] == len(result["articles"])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
