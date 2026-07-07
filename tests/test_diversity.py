import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Agent.tools.diversity_tool import diversify, calculate_similarity_matrix, evaluate_diversity


def create_test_articles():
    return [
        {"id": "1", "title": "AI 芯片性能大幅提升", "content": "最新 AI 芯片在性能和能效方面都有显著提升。", "source": "TechNews", "url": "https://example.com/1", "published_at": "2026-07-06", "category": "technology"},
        {"id": "2", "title": "AI 模型训练效率优化", "content": "研究人员开发了新的 AI 训练方法，大幅提升了效率。", "source": "TechNews", "url": "https://example.com/2", "published_at": "2026-07-06", "category": "technology"},
        {"id": "3", "title": "股市受降息影响上涨", "content": "美联储宣布降息后，全球股市普遍上涨。", "source": "FinanceDaily", "url": "https://example.com/3", "published_at": "2026-07-06", "category": "finance"},
        {"id": "4", "title": "新能源汽车销量创新高", "content": "新能源汽车市场持续火热，月度销量创历史新高。", "source": "AutoWorld", "url": "https://example.com/4", "published_at": "2026-07-06", "category": "business"},
        {"id": "5", "title": "AI 应用场景扩展", "content": "人工智能技术在医疗、教育等领域的应用不断扩展。", "source": "TechNews", "url": "https://example.com/5", "published_at": "2026-07-06", "category": "technology"},
        {"id": "6", "title": "美元汇率波动分析", "content": "美元汇率近期波动较大，投资者需谨慎。", "source": "FinanceDaily", "url": "https://example.com/6", "published_at": "2026-07-06", "category": "finance"},
        {"id": "7", "title": "科技公司财报发布", "content": "多家科技巨头发布季度财报，业绩超出预期。", "source": "TechNews", "url": "https://example.com/7", "published_at": "2026-07-06", "category": "technology"},
        {"id": "8", "title": "电商行业发展趋势", "content": "电商行业呈现新的发展趋势，直播带货持续火爆。", "source": "BusinessWeek", "url": "https://example.com/8", "published_at": "2026-07-06", "category": "business"},
    ]


def test_diversify_empty_input():
    result = diversify([])
    assert len(result) == 0


def test_diversify_single_article():
    articles = [{"id": "1", "title": "test", "content": "test content", "source": "test", "url": "https://example.com", "published_at": "2026-07-06"}]
    result = diversify(articles, limit=1)
    assert len(result) == 1
    assert result[0]["id"] == "1"


def test_diversify_lambda_1_equals_relevance():
    articles = create_test_articles()
    relevance_scores = [10.0, 9.0, 8.0, 7.0, 6.0, 5.0, 4.0, 3.0]
    
    result = diversify(articles, relevance_scores=relevance_scores, limit=3, lambda_param=1.0)
    
    assert len(result) == 3
    assert result[0]["id"] == "1"
    assert result[1]["id"] == "2"
    assert result[2]["id"] == "3"


def test_diversify_lambda_0_maximizes_diversity():
    articles = create_test_articles()
    relevance_scores = [10.0] * 8
    
    result = diversify(articles, relevance_scores=relevance_scores, limit=4, lambda_param=0.0)
    
    assert len(result) == 4
    
    categories = [a["category"] for a in result]
    assert len(set(categories)) >= 2, "lambda=0 should spread across categories"


def test_diversify_category_quota():
    articles = create_test_articles()
    relevance_scores = [10.0] * len(articles)
    
    result = diversify(articles, relevance_scores=relevance_scores, limit=3, lambda_param=0.7, category_quota=1)
    
    assert len(result) == 3
    
    categories = [a["category"] for a in result]
    cat_counts = {cat: categories.count(cat) for cat in set(categories)}
    assert len(cat_counts) >= 2, "should have multiple categories with quota=1"


def test_diversify_all_same_category():
    articles = [
        {"id": "1", "title": "AI chip", "content": "AI chip news", "source": "TechNews", "url": "https://example.com/1", "published_at": "2026-07-06", "category": "technology"},
        {"id": "2", "title": "AI model", "content": "AI model news", "source": "TechNews", "url": "https://example.com/2", "published_at": "2026-07-06", "category": "technology"},
        {"id": "3", "title": "AI application", "content": "AI application news", "source": "TechNews", "url": "https://example.com/3", "published_at": "2026-07-06", "category": "technology"},
    ]
    
    relevance_scores = [5.0, 4.0, 3.0]
    result = diversify(articles, relevance_scores=relevance_scores, limit=2, lambda_param=0.5)
    
    assert len(result) == 2
    assert result[0]["id"] == "1"


def test_similarity_matrix_shape():
    articles = create_test_articles()[:4]
    matrix = calculate_similarity_matrix(articles)
    
    assert len(matrix) == 4
    assert all(len(row) == 4 for row in matrix)


def test_similarity_matrix_diagonal():
    articles = create_test_articles()[:3]
    matrix = calculate_similarity_matrix(articles)
    
    for i in range(3):
        assert matrix[i][i] == 1.0


def test_similarity_matrix_range():
    articles = create_test_articles()[:4]
    matrix = calculate_similarity_matrix(articles)
    
    for i in range(4):
        for j in range(4):
            assert 0.0 <= matrix[i][j] <= 1.0


def test_evaluate_diversity_empty():
    score, entropy = evaluate_diversity([])
    assert score == 0.0
    assert entropy == 0.0


def test_evaluate_diversity_single():
    articles = [{"id": "1", "title": "test", "content": "test", "source": "test", "url": "https://example.com", "published_at": "2026-07-06", "category": "general"}]
    score, entropy = evaluate_diversity(articles)
    assert score == 0.0
    assert entropy == 0.0


def test_evaluate_diversity_diverse_set():
    articles = create_test_articles()[:4]
    score, entropy = evaluate_diversity(articles)
    
    assert 0.0 <= score <= 1.0
    assert 0.0 <= entropy <= 1.0


def test_evaluate_diversity_similar_set():
    articles = [
        {"id": "1", "title": "Apple AI chip M3", "content": "Apple releases new AI chip M3 with improved performance.", "source": "TechNews", "url": "https://example.com/1", "published_at": "2026-07-06", "category": "technology"},
        {"id": "2", "title": "Apple AI chip M3 Pro", "content": "Apple introduces AI chip M3 Pro with enhanced capabilities.", "source": "TechNews", "url": "https://example.com/2", "published_at": "2026-07-06", "category": "technology"},
        {"id": "3", "title": "Apple AI chip M3 Max", "content": "Apple launches AI chip M3 Max with maximum performance.", "source": "TechNews", "url": "https://example.com/3", "published_at": "2026-07-06", "category": "technology"},
    ]
    
    score, entropy = evaluate_diversity(articles)
    assert score < 0.7, "Highly similar articles should have lower diversity score"


def test_diversify_improves_diversity():
    articles = create_test_articles()
    relevance_scores = [10.0, 9.5, 9.0, 8.5, 8.0, 7.5, 7.0, 6.5]
    
    diverse_result = diversify(articles, relevance_scores=relevance_scores, limit=4, lambda_param=0.5)
    
    relevance_only = sorted(articles, key=lambda x: relevance_scores[articles.index(x)], reverse=True)[:4]
    
    diverse_score, _ = evaluate_diversity(diverse_result)
    relevance_score, _ = evaluate_diversity(relevance_only)
    
    assert diverse_score >= relevance_score, "Diversified result should have higher diversity"


def test_diversify_preserves_top_relevance():
    articles = create_test_articles()
    relevance_scores = [100.0] + [1.0] * (len(articles) - 1)
    
    result = diversify(articles, relevance_scores=relevance_scores, limit=3, lambda_param=0.7)
    
    assert result[0]["id"] == "1", "Top relevance article should still be first"


def test_diversify_invalid_relevance_length():
    articles = create_test_articles()[:3]
    relevance_scores = [1.0, 2.0]
    
    try:
        diversify(articles, relevance_scores=relevance_scores, limit=2)
        assert False, "Should raise ValueError"
    except ValueError:
        pass


def test_diversify_invalid_lambda():
    articles = create_test_articles()[:2]
    
    try:
        diversify(articles, limit=2, lambda_param=1.5)
        assert False, "Should raise ValueError"
    except ValueError:
        pass
    
    try:
        diversify(articles, limit=2, lambda_param=-0.1)
        assert False, "Should raise ValueError"
    except ValueError:
        pass
