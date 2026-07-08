from __future__ import annotations

import re
import logging
from collections import Counter
from math import log, sqrt
from typing import List, Dict, Any, Optional, Tuple

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def tokenize(text: str) -> List[str]:
    text = re.sub(r"[^\w\u4e00-\u9fff\s]", " ", text.lower())
    tokens = text.split()
    return [t for t in tokens if len(t) >= 2]


def compute_tf(tokens: List[str]) -> Counter:
    return Counter(tokens)


def compute_idf(corpus: List[List[str]]) -> dict:
    doc_count = len(corpus)
    idf = {}
    for doc in corpus:
        unique_tokens = set(doc)
        for token in unique_tokens:
            idf[token] = idf.get(token, 0) + 1
    for token, count in idf.items():
        idf[token] = log(doc_count / (count + 1)) + 1
    return idf


def compute_tfidf_vector(tokens: List[str], idf: dict, vocab: List[str]) -> List[float]:
    tf = compute_tf(tokens)
    vector = []
    for token in vocab:
        tf_val = tf.get(token, 0) / max(len(tokens), 1)
        idf_val = idf.get(token, 1)
        vector.append(tf_val * idf_val)
    return vector


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = sqrt(sum(a * a for a in vec1))
    norm2 = sqrt(sum(b * b for b in vec2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot_product / (norm1 * norm2)


def jaccard_similarity(tokens1: List[str], tokens2: List[str]) -> float:
    set1 = set(tokens1)
    set2 = set(tokens2)
    intersection = set1 & set2
    union = set1 | set2
    if not union:
        return 0.0
    return len(intersection) / len(union)


def get_article_text(article: Dict[str, Any]) -> str:
    title = article.get("title", "") or ""
    content = article.get("content", "") or ""
    return f"{title} {content}"


def calculate_text_similarity(article1: Dict[str, Any], article2: Dict[str, Any]) -> float:
    text1 = get_article_text(article1)
    text2 = get_article_text(article2)
    
    tokens1 = tokenize(text1)
    tokens2 = tokenize(text2)
    
    if not tokens1 or not tokens2:
        return 0.0
    
    vocab = sorted(set(tokens1) | set(tokens2))
    idf = compute_idf([tokens1, tokens2])
    
    vec1 = compute_tfidf_vector(tokens1, idf, vocab)
    vec2 = compute_tfidf_vector(tokens2, idf, vocab)
    
    cos_sim = cosine_similarity(vec1, vec2)
    jac_sim = jaccard_similarity(tokens1, tokens2)
    
    return 0.6 * cos_sim + 0.4 * jac_sim


def normalize_url(url: str) -> str:
    url = url.lower().strip()
    url = re.sub(r'https?://', '', url)
    url = re.sub(r'www\.', '', url)
    url = re.sub(r'\?.*$', '', url)
    url = re.sub(r'#.*$', '', url)
    url = re.sub(r'/+$', '', url)
    return url


def deduplicate_by_url(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen_urls = set()
    unique_articles = []
    
    for article in articles:
        url = article.get("url", "") or ""
        normalized_url = normalize_url(url)
        
        if normalized_url and normalized_url not in seen_urls:
            seen_urls.add(normalized_url)
            unique_articles.append(article)
    
    return unique_articles


def deduplicate_by_title(articles: List[Dict[str, Any]], threshold: float = 0.8) -> List[Dict[str, Any]]:
    if not articles:
        return []
    
    unique_articles = [articles[0]]
    
    for article in articles[1:]:
        is_duplicate = False
        
        for unique in unique_articles:
            sim = calculate_text_similarity(
                {"title": article.get("title", "")},
                {"title": unique.get("title", "")}
            )
            
            if sim >= threshold:
                is_duplicate = True
                break
        
        if not is_duplicate:
            unique_articles.append(article)
    
    return unique_articles


def deduplicate_by_content(articles: List[Dict[str, Any]], threshold: float = 0.7) -> List[Dict[str, Any]]:
    if not articles:
        return []
    
    unique_articles = [articles[0]]
    
    for article in articles[1:]:
        is_duplicate = False
        
        for unique in unique_articles:
            sim = calculate_text_similarity(article, unique)
            
            if sim >= threshold:
                is_duplicate = True
                break
        
        if not is_duplicate:
            unique_articles.append(article)
    
    return unique_articles


def dedup_articles_tool(
    articles: List[Dict[str, Any]],
    method: str = "all",
    threshold: float = 0.7
) -> Dict[str, Any]:
    """
    新闻去重工具
    
    Args:
        articles: 文章列表
        method: 去重方法，可选值: 'url', 'title', 'content', 'all'
        threshold: 相似度阈值（用于标题和内容去重）
    
    Returns:
        去重结果，包含去重后的文章和统计信息
    """
    logger.info(f"🔧 去重工具被调用！方法: {method}, 阈值: {threshold}, 文章数量: {len(articles) if articles else 0}")
    
    if not articles:
        logger.info("🔧 去重工具结束：无文章")
        return {"articles": [], "removed_count": 0, "method": method}
    
    original_count = len(articles)
    
    if method == "url":
        result = deduplicate_by_url(articles)
    elif method == "title":
        result = deduplicate_by_title(articles, threshold)
    elif method == "content":
        result = deduplicate_by_content(articles, threshold)
    elif method == "all":
        result = deduplicate_by_url(articles)
        result = deduplicate_by_title(result, threshold)
        result = deduplicate_by_content(result, threshold)
    else:
        raise ValueError(f"未知的去重方法: {method}")
    
    removed_count = original_count - len(result)
    
    return {
        "articles": result,
        "removed_count": removed_count,
        "original_count": original_count,
        "method": method,
        "threshold": threshold
    }


def cluster_by_category(articles: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    按类别聚类文章
    
    Args:
        articles: 文章列表
    
    Returns:
        类别到文章列表的映射
    """
    clusters = {}
    
    for article in articles:
        category = article.get("category") or "general"
        
        if category not in clusters:
            clusters[category] = []
        
        clusters[category].append(article)
    
    return clusters


def cluster_by_tfidf(
    articles: List[Dict[str, Any]],
    num_clusters: int = 5,
    threshold: float = 0.5
) -> Dict[str, List[Dict[str, Any]]]:
    """
    使用TF-IDF进行内容聚类
    
    Args:
        articles: 文章列表
        num_clusters: 期望聚类数量
        threshold: 相似度阈值
    
    Returns:
        聚类结果，键为cluster_0, cluster_1等
    """
    if not articles:
        return {}
    
    tokenized = [tokenize(get_article_text(a)) for a in articles]
    vocab = sorted(set(token for tokens in tokenized for token in tokens))
    
    if not vocab:
        return {"cluster_0": articles}
    
    idf = compute_idf(tokenized)
    vectors = [compute_tfidf_vector(tokens, idf, vocab) for tokens in tokenized]
    
    clusters = {}
    visited = set()
    
    cluster_id = 0
    for i, article in enumerate(articles):
        if i in visited:
            continue
        
        current_cluster = [article]
        visited.add(i)
        
        for j, other_article in enumerate(articles):
            if j in visited:
                continue
            
            sim = cosine_similarity(vectors[i], vectors[j])
            if sim >= threshold:
                current_cluster.append(other_article)
                visited.add(j)
        
        if current_cluster:
            clusters[f"cluster_{cluster_id}"] = current_cluster
            cluster_id += 1
    
    if len(clusters) > num_clusters:
        sorted_clusters = sorted(clusters.items(), key=lambda x: len(x[1]), reverse=True)
        clusters = dict(sorted_clusters[:num_clusters])
    
    return clusters


def cluster_articles_tool(
    articles: List[Dict[str, Any]],
    method: str = "category",
    num_clusters: int = 5,
    threshold: float = 0.5
) -> Dict[str, Any]:
    """
    新闻聚类工具
    
    Args:
        articles: 文章列表
        method: 聚类方法，可选值: 'category', 'tfidf', 'hybrid'
        num_clusters: 期望聚类数量（仅TF-IDF方法）
        threshold: 相似度阈值（仅TF-IDF方法）
    
    Returns:
        聚类结果，包含各个簇的文章和统计信息
    """
    logger.info(f"🔧 聚类工具被调用！方法: {method}, 聚类数: {num_clusters}, 阈值: {threshold}, 文章数量: {len(articles) if articles else 0}")
    
    if not articles:
        logger.info("🔧 聚类工具结束：无文章")
        return {"clusters": {}, "cluster_count": 0, "method": method}
    
    if method == "category":
        clusters = cluster_by_category(articles)
    elif method == "tfidf":
        clusters = cluster_by_tfidf(articles, num_clusters, threshold)
    elif method == "hybrid":
        category_clusters = cluster_by_category(articles)
        clusters = {}
        
        cluster_id = 0
        for cat, cat_articles in category_clusters.items():
            if len(cat_articles) <= 3:
                clusters[f"cluster_{cluster_id}"] = cat_articles
                cluster_id += 1
            else:
                tfidf_clusters = cluster_by_tfidf(cat_articles, min(num_clusters, len(cat_articles)), threshold)
                for _, sub_articles in tfidf_clusters.items():
                    clusters[f"cluster_{cluster_id}"] = sub_articles
                    cluster_id += 1
    else:
        raise ValueError(f"未知的聚类方法: {method}")
    
    cluster_count = len(clusters)
    
    return {
        "clusters": clusters,
        "cluster_count": cluster_count,
        "total_articles": len(articles),
        "method": method,
        "num_clusters": num_clusters,
        "threshold": threshold
    }


dedup_tool_schema = {
    "type": "function",
    "function": {
        "name": "dedup_articles_tool",
        "description": "对新闻文章进行去重处理，支持URL去重、标题去重、内容去重和综合去重",
        "parameters": {
            "type": "object",
            "properties": {
                "articles": {"type": "array", "items": {"type": "object"}, "description": "文章列表，包含title、content、url、category等字段"},
                "method": {"type": "string", "enum": ["url", "title", "content", "all"], "description": "去重方法"},
                "threshold": {"type": "number", "description": "相似度阈值(0~1)"}
            },
            "required": ["articles"]
        }
    }
}


cluster_tool_schema = {
    "type": "function",
    "function": {
        "name": "cluster_articles_tool",
        "description": "对新闻文章进行聚类处理，支持按类别聚类、TF-IDF内容聚类和混合聚类",
        "parameters": {
            "type": "object",
            "properties": {
                "articles": {"type": "array", "items": {"type": "object"}, "description": "文章列表，包含title、content、category等字段"},
                "method": {"type": "string", "enum": ["category", "tfidf", "hybrid"], "description": "聚类方法"},
                "num_clusters": {"type": "integer", "description": "期望聚类数量"},
                "threshold": {"type": "number", "description": "相似度阈值(0~1)"}
            },
            "required": ["articles"]
        }
    }
}
