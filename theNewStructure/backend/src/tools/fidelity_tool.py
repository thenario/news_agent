from __future__ import annotations

import re
from collections import Counter
from math import log, sqrt
from typing import List, Dict, Any


def tokenize(text: str) -> List[str]:
    """中文和英文分词处理"""
    text = re.sub(r"[^\w\u4e00-\u9fff\s]", " ", text.lower())
    tokens = text.split()
    return [t for t in tokens if len(t) >= 2]


def compute_tf(tokens: List[str]) -> Counter:
    """计算词频"""
    return Counter(tokens)


def compute_idf(corpus: List[List[str]]) -> dict:
    """计算逆文档频率"""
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
    """计算TF-IDF向量"""
    tf = compute_tf(tokens)
    vector = []
    for token in vocab:
        tf_val = tf.get(token, 0) / max(len(tokens), 1)
        idf_val = idf.get(token, 1)
        vector.append(tf_val * idf_val)
    return vector


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """计算余弦相似度"""
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = sqrt(sum(a ** 2 for a in vec1))
    norm2 = sqrt(sum(b ** 2 for b in vec2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot_product / (norm1 * norm2)


def extract_keywords(tokens: List[str], top_n: int = 10) -> List[str]:
    """提取文本中的关键词"""
    counter = Counter(tokens)
    return [word for word, _ in counter.most_common(top_n)]


def check_fidelity(original_text: str, summary: str) -> Dict[str, Any]:
    """
    检查摘要与原始文本的忠实度
    
    Args:
        original_text: 原始文本内容
        summary: 待校验的摘要内容
    
    Returns:
        包含忠实度分数、相似度、覆盖度、幻觉风险等指标的字典
    """
    # 分词处理
    original_tokens = tokenize(original_text)
    summary_tokens = tokenize(summary)
    
    # 处理空文本情况
    if not original_tokens or not summary_tokens:
        return {
            "fidelity_score": 0.0,
            "similarity_score": 0.0,
            "coverage_score": 0.0,
            "hallucination_risk": 1.0,
            "explanation": "原始文本或摘要为空"
        }
    
    # 构建词汇表和计算IDF
    vocab = sorted(set(original_tokens) | set(summary_tokens))
    idf = compute_idf([original_tokens, summary_tokens])
    
    # 计算TF-IDF向量
    original_vec = compute_tfidf_vector(original_tokens, idf, vocab)
    summary_vec = compute_tfidf_vector(summary_tokens, idf, vocab)
    
    # 计算余弦相似度
    similarity_score = cosine_similarity(original_vec, summary_vec)
    
    # 计算关键词覆盖度
    original_keywords = set(extract_keywords(original_tokens, top_n=15))
    summary_keywords = set(extract_keywords(summary_tokens, top_n=10))
    
    coverage_score = len(original_keywords & summary_keywords) / len(original_keywords) if original_keywords else 0.0
    
    # 评估幻觉风险：摘要中出现但原文中没有的词汇比例
    summary_unique_tokens = set(summary_tokens) - set(original_tokens)
    hallucination_ratio = len(summary_unique_tokens) / max(len(summary_tokens), 1)
    
    # 综合忠实度分数：关键词覆盖度(60%) + 反幻觉风险(40%)
    fidelity_score = 0.6 * coverage_score + 0.4 * (1 - hallucination_ratio)
    
    # 生成解释说明
    if fidelity_score >= 0.8:
        explanation = "摘要忠实度高，准确反映了原文内容"
    elif fidelity_score >= 0.6:
        explanation = "摘要基本忠实，但可能存在少量信息偏差"
    elif fidelity_score >= 0.4:
        explanation = "摘要忠实度一般，存在部分信息遗漏或偏差"
    else:
        explanation = "摘要忠实度较低，可能存在较多信息偏差或幻觉"
    
    return {
        "fidelity_score": round(fidelity_score, 4),
        "similarity_score": round(similarity_score, 4),
        "coverage_score": round(coverage_score, 4),
        "hallucination_risk": round(hallucination_ratio, 4),
        "explanation": explanation,
        "original_keywords": list(original_keywords),
        "summary_keywords": list(summary_keywords)
    }


# 工具schema定义
fidelity_tool_schema = {
    "type": "function",
    "function": {
        "name": "check_fidelity",
        "description": "检查摘要与原始文本的忠实度，评估摘要是否准确反映原文内容",
        "parameters": {
            "type": "object",
            "properties": {
                "original_text": {"type": "string", "description": "原始文本内容"},
                "summary": {"type": "string", "description": "待校验的摘要内容"}
            },
            "required": ["original_text", "summary"]
        }
    }
}