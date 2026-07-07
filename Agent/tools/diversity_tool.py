from __future__ import annotations

import re
from collections import Counter
from math import log, sqrt
from typing import List, Optional, Tuple, Dict, Any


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


def get_article_category(article: Dict[str, Any]) -> str:
    return article.get("category") or "general"


def calculate_similarity_matrix(articles: List[Dict[str, Any]]) -> List[List[float]]:
    if len(articles) == 0:
        return []
    
    tokenized = [tokenize(get_article_text(a)) for a in articles]
    
    n = len(articles)
    matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                matrix[i][j] = 1.0
            else:
                cos_sim = 0.0
                if tokenized[i] and tokenized[j]:
                    vocab = sorted(set(tokenized[i]) | set(tokenized[j]))
                    idf = compute_idf([tokenized[i], tokenized[j]])
                    vec1 = compute_tfidf_vector(tokenized[i], idf, vocab)
                    vec2 = compute_tfidf_vector(tokenized[j], idf, vocab)
                    cos_sim = cosine_similarity(vec1, vec2)
                
                jac_sim = jaccard_similarity(tokenized[i], tokenized[j])
                
                matrix[i][j] = 0.6 * cos_sim + 0.4 * jac_sim
    return matrix


def diversify(
    articles: List[Dict[str, Any]],
    relevance_scores: Optional[List[float]] = None,
    limit: int = 5,
    lambda_param: float = 0.7,
    category_quota: int = 1,
) -> List[Dict[str, Any]]:
    if not articles:
        return []
    
    limit = min(limit, len(articles))
    
    if relevance_scores is None:
        relevance_scores = [1.0] * len(articles)
    elif len(relevance_scores) != len(articles):
        raise ValueError("relevance_scores length must match articles length")
    
    if lambda_param < 0 or lambda_param > 1:
        raise ValueError("lambda_param must be between 0 and 1")
    
    if lambda_param == 1.0:
        indexed = list(enumerate(articles))
        indexed.sort(key=lambda x: relevance_scores[x[0]], reverse=True)
        return [article for _, article in indexed[:limit]]
    
    n = len(articles)
    sim_matrix = calculate_similarity_matrix(articles)
    
    selected_indices: List[int] = []
    remaining_indices = set(range(n))
    
    if category_quota > 0:
        category_groups: dict = {}
        for idx, article in enumerate(articles):
            cat = get_article_category(article)
            if cat not in category_groups:
                category_groups[cat] = []
            category_groups[cat].append(idx)
        
        for cat, group in category_groups.items():
            if group and len(selected_indices) < limit:
                best_idx = max(group, key=lambda i: relevance_scores[i])
                if best_idx not in selected_indices:
                    selected_indices.append(best_idx)
                    remaining_indices.remove(best_idx)
    
    while len(selected_indices) < limit and remaining_indices:
        best_idx = -1
        best_score = float("-inf")
        
        for idx in remaining_indices:
            relevance = relevance_scores[idx]
            max_sim = 0.0
            for sel_idx in selected_indices:
                max_sim = max(max_sim, sim_matrix[idx][sel_idx])
            
            mmr_score = lambda_param * relevance - (1 - lambda_param) * max_sim
            
            if mmr_score > best_score:
                best_score = mmr_score
                best_idx = idx
        
        if best_idx >= 0:
            selected_indices.append(best_idx)
            remaining_indices.remove(best_idx)
    
    return [articles[i] for i in selected_indices]


def evaluate_diversity(articles: List[Dict[str, Any]]) -> Tuple[float, float]:
    if len(articles) < 2:
        return 0.0, 0.0
    
    n = len(articles)
    categories = [get_article_category(a) for a in articles]
    sources = [a.get("source") or "unknown" for a in articles]
    
    def normalized_entropy(items: List[str]) -> float:
        counts = Counter(items)
        total = len(items)
        if total == 0:
            return 0.0
        num_unique = len(counts)
        if num_unique == 1:
            return 0.0
        max_entropy = log(num_unique)
        entropy = 0.0
        for count in counts.values():
            prob = count / total
            entropy -= prob * log(prob)
        return entropy / max_entropy
    
    cat_entropy = normalized_entropy(categories)
    source_entropy = normalized_entropy(sources)
    
    sim_matrix = calculate_similarity_matrix(articles)
    avg_sim = 0.0
    count = 0
    for i in range(n):
        for j in range(i + 1, n):
            avg_sim += sim_matrix[i][j]
            count += 1
    avg_sim = avg_sim / count if count > 0 else 0.0
    
    diversity_score = 1.0 - avg_sim
    return diversity_score, (cat_entropy + source_entropy) / 2


diversity_tool_schema = {
    "type": "function",
    "function": {
        "name": "diversify",
        "description": "对推荐文章列表进行多样性优化，使用MMR算法平衡相关性和多样性",
        "parameters": {
            "type": "object",
            "properties": {
                "articles": {"type": "array", "items": {"type": "object"}, "description": "文章列表，包含title、content、category等字段"},
                "relevance_scores": {"type": "array", "items": {"type": "number"}, "description": "每篇文章的相关性分数"},
                "limit": {"type": "integer", "description": "返回文章数量"},
                "lambda_param": {"type": "number", "description": "相关性权重(0~1)，越大越偏向相关性"},
                "category_quota": {"type": "integer", "description": "每个类别至少选几篇"}
            },
            "required": ["articles"]
        }
    }
}
