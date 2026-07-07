-- 1. 激活 vector 扩展（必须最先执行）
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. 创建原始新闻表
CREATE TABLE IF NOT EXISTS original_news (
    id UUID PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    url VARCHAR(512) UNIQUE,
    publish_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. 创建新闻向量切片表
CREATE TABLE IF NOT EXISTS news_embeddings (
    id SERIAL PRIMARY KEY,
    article_id UUID REFERENCES original_news(id) ON DELETE CASCADE,
    chunk_content TEXT NOT NULL,
    embedding vector(1536), 
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. 创建 HNSW 索引
CREATE INDEX ON news_embeddings USING hnsw (embedding vector_cosine_ops);