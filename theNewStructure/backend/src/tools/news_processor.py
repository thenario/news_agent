import json

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans

from src.models import Article


# ══════════════════════════════════════════════════════════════
# 算法层 — 去重
# ══════════════════════════════════════════════════════════════

def dedup_by_url(articles: list[Article]) -> list[Article]:
    """基于 URL 精确去重：相同 url 只保留第一个。

    Args:
        articles: 输入文章列表。

    Returns:
        去重后的文章列表。
    """
    seen:set[str]=set()
    result:list[Article]=[]
    for a in articles:
        url=a["url"]
        if url not in seen:
            seen.add(url)
            result.append(a)
    return result


def dedup_by_title_similarity(
    articles: list[Article],
    threshold: float = 0.8,
) -> list[Article]:
    """基于标题文本相似度去重（余弦相似度）。

    Args:
        articles: 输入文章列表。
        threshold: 相似度阈值，高于此值视为重复。

    Returns:
        去重后的文章列表。
    """
    if not articles:
        return []
    titles=[a["title"] for a in articles]
    vec=TfidfVectorizer()
    tfidf=vec.fit_transform(titles)
    sim_matrix=cosine_similarity(tfidf)

    n=len(articles)
    keep=[True]*n

    for i in range(n):
        if not keep[i]:
            continue

        for j in range(i+1,n):
            if sim_matrix[i][j]>=threshold:
                keep[j]=False
    return [articles[i] for i in range(n) if keep[i]]


def dedup_by_content_similarity(
    articles: list[Article],
    threshold: float = 0.85,
) -> list[Article]:
    """基于正文内容相似度去重。

    Args:
        articles: 输入文章列表。
        threshold: 相似度阈值。

    Returns:
        去重后的文章列表。
    """
    if not articles:
        return []
    contents=[a["content"] for a in articles]
    vec=TfidfVectorizer()
    tfidf=vec.fit_transform(contents)

    sim_matrix=cosine_similarity(tfidf)

    n=len(articles)
    keep=[True]*n

    for i in range(n):
        if not keep[i]:
            continue
        for j in range(i+1,n):
            if sim_matrix[i][j]>=threshold:
                keep[j]=False
    return [articles[i] for i in range(n) if keep[i]]


def dedup_articles(
    articles: list[Article],
    title_threshold: float = 0.8,
    content_threshold: float = 0.85,
) -> list[Article]:
    """去重主入口：依次执行 url 去重 → 标题去重 → 内容去重。

    Args:
        articles: 输入文章列表。
        title_threshold: 标题相似度阈值。
        content_threshold: 内容相似度阈值。

    Returns:
        最终去重后的文章列表。
    """
    articles=dedup_by_url(articles)
    articles=dedup_by_title_similarity(articles,title_threshold)
    articles=dedup_by_content_similarity(articles,content_threshold)
    return articles


# ══════════════════════════════════════════════════════════════
# 算法层 — 聚类
# ══════════════════════════════════════════════════════════════

def cluster_by_category(articles: list[Article]) -> dict[str, list[Article]]:
    """按 category 字段分组聚类。

    Returns:
        {类别名称 -> 该类别文章列表}
    """
    result:dict[str,list[Article]]={}
    for a in articles:
        cat = a["category"]or"其他"
        if cat not in result:
            result[cat]=[]
        result[cat].append(a)
    return result  


def cluster_by_tfidf(
    articles: list[Article],
    n_clusters: int = 5,
    max_features: int = 1000,
) -> list[list[Article]]:
    """基于 TF-IDF + KMeans 的正文内容聚类。

    Args:
        articles: 输入文章列表。
        n_clusters: 聚类簇数。
        max_features: TF-IDF 最大特征数。

    Returns:
        聚类结果，每个元素是一组文章。
    """
    if not articles:
        return []
    contents = [a["content"] for a in articles]
    vec = TfidfVectorizer(max_features=max_features)
    tfidf = vec.fit_transform(contents)
    km = KMeans(n_clusters=n_clusters)
    labels = km.fit_predict(tfidf)
    result = [[] for _ in range(n_clusters)]
    for i, a in enumerate(articles):
        result[labels[i]].append(a)
    return result


def cluster_by_title_keywords(
    articles: list[Article],
    n_clusters: int = 4,
) -> list[list[Article]]:
    """基于标题关键词的主题聚类（适用于短文本）。

    Args:
        articles: 输入文章列表。
        n_clusters: 聚类簇数。

    Returns:
        聚类结果。
    """
    if not articles:
        return []
    titles = [a["title"] for a in articles]
    vec = TfidfVectorizer(max_features=500)
    tfidf = vec.fit_transform(titles)
    km = KMeans(n_clusters=n_clusters)
    labels = km.fit_predict(tfidf)
    result = [[] for _ in range(n_clusters)]
    for i, a in enumerate(articles):
        result[labels[i]].append(a)
    return result


def cluster_articles(
    articles: list[Article],
    method: str = "category",
    n_clusters: int = 5,
) -> list[list[Article]]:
    """聚类主入口。

    Args:
        articles: 输入文章列表。
        method: 聚类方法，可选 "category" | "tfidf" | "title_keywords"。
        n_clusters: 仅 method="tfidf" 或 "title_keywords" 时生效。

    Returns:
        聚类结果，每个元素是一组文章。
    """
    if method == "category":
        return list(cluster_by_category(articles).values())
    elif method == "tfidf":
        return cluster_by_tfidf(articles, n_clusters)
    elif method == "title_keywords":
        return cluster_by_title_keywords(articles, n_clusters)
    return []


# ══════════════════════════════════════════════════════════════
# 工具层 — 给 NewsAgent 调用的包装函数 + Schema
# ══════════════════════════════════════════════════════════════

def dedup_articles_tool(
    articles_json: str,
    method: str = "url",
    threshold: float = 0.8,
) -> str:
    """对新闻文章列表进行去重（工具函数，供 LLM 调用）。

    Args:
        articles_json: 文章列表的 JSON 字符串。
        method: 去重方式，"url" | "title" | "content"。
        threshold: 标题/内容相似度阈值（仅 method="title" 或 "content" 时生效）。

    Returns:
        去重后的文章列表 JSON 字符串。
    """
    articles: list[Article] = json.loads(articles_json)

    if method == "url":
        result = dedup_by_url(articles)
    elif method == "title":
        result = dedup_by_title_similarity(articles, threshold)
    elif method == "content":
        result = dedup_by_content_similarity(articles, threshold)
    else:
        result = articles

    return json.dumps(result, ensure_ascii=False)


dedup_tool_schema = {
    "type": "function",
    "function": {
        "name": "dedup_articles_tool",
        "description": "对新闻文章进行去重，支持 URL 精确去重、标题相似度去重、正文相似度去重",
        "parameters": {
            "type": "object",
            "properties": {
                "articles_json": {
                    "type": "string",
                    "description": "新闻文章列表的 JSON 字符串",
                },
                "method": {
                    "type": "string",
                    "enum": ["url", "title", "content"],
                    "description": "去重方式：url=链接去重，title=标题去重，content=正文去重",
                },
                "threshold": {
                    "type": "number",
                    "description": "相似度阈值（仅 title/content 时使用），默认 0.8",
                },
            },
            "required": ["articles_json", "method"],
        },
    },
}


def cluster_articles_tool(
    articles_json: str,
    method: str = "category",
    n_clusters: int = 5,
) -> str:
    """对新闻文章进行聚类分组（工具函数，供 LLM 调用）。

    Args:
        articles_json: 文章列表的 JSON 字符串。
        method: 聚类方式，"category" | "tfidf" | "title_keywords"。
        n_clusters: 聚类簇数（仅 method="tfidf" 或 "title_keywords" 时生效）。

    Returns:
        聚类结果的 JSON 字符串，格式为 [[文章1, 文章2], [文章3, 文章4, 文章5], ...]。
    """
    articles: list[Article] = json.loads(articles_json)

    result = cluster_articles(articles, method, n_clusters)

    return json.dumps(result, ensure_ascii=False)


cluster_tool_schema = {
    "type": "function",
    "function": {
        "name": "cluster_articles_tool",
        "description": "对新闻文章进行聚类分组，支持按类别分组、TF-IDF 内容聚类、标题关键词聚类",
        "parameters": {
            "type": "object",
            "properties": {
                "articles_json": {
                    "type": "string",
                    "description": "新闻文章列表的 JSON 字符串",
                },
                "method": {
                    "type": "string",
                    "enum": ["category", "tfidf", "title_keywords"],
                    "description": "聚类方式：category=按类别，tfidf=正文聚类，title_keywords=标题聚类",
                },
                "n_clusters": {
                    "type": "integer",
                    "description": "聚类簇数（仅 tfidf/title_keywords 时生效），默认 5",
                },
            },
            "required": ["articles_json", "method"],
        },
    },
}
