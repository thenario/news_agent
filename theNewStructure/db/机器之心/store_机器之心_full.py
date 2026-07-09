import os
import sys
import json
import uuid
import datetime
from pathlib import Path

# 确保能找到 db/ 下的 sqlite 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg2
from pgvector.psycopg2 import register_vector
from openai import OpenAI
from dotenv import load_dotenv

from sqlite.models import Article, Base
from sqlite.connection import SessionLocal, engine

load_dotenv()

ali_client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url=os.getenv("BASE_URL")
)


def init_sqlite():
    Base.metadata.create_all(bind=engine)
    print("[SQLite] 表初始化完成")


def check_exists(url: str) -> bool:
    db = SessionLocal()
    try:
        return db.query(Article).filter(Article.url == url).first() is not None
    finally:
        db.close()


def split_chunks(text: str, size: int = 800, overlap: int = 150) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start += (size - overlap)
    if start < len(text):
        tail = text[start:].strip()
        if tail:
            chunks.append(tail)
    return chunks


def get_embedding(text: str) -> list[float]:
    resp = ali_client.embeddings.create(
        input=text, model=os.getenv("MODEL_NAME", "text-embedding-v3"),
        dimensions=1536
    )
    return resp.data[0].embedding


def save_to_sqlite(item: dict, article_uuid: str):
    db = SessionLocal()
    try:
        article = Article(
            id=article_uuid,
            source_id=item["source_id"],
            title=item["title"],
            content=item["content"],
            source="机器之心",
            url=item["url"],
            published_at=datetime.datetime.strptime(item["published_at"], "%Y-%m-%d") if item.get("published_at") else None,
            status="raw",
            metadata_json=item.get("metadata_json"),
        )
        db.add(article)
        db.commit()
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


def save_to_pg(item: dict, article_uuid: str, chunks_with_vec):
    conn = psycopg2.connect(
        host="localhost", port=5432,
        user="news_admin", password="MySecurePassword2026",
        dbname="news_agent_db"
    )
    register_vector(conn)
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO original_news (id, title, content, url, publish_time)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (url) DO NOTHING;
        """, (article_uuid, item["title"], item["content"], item["url"], datetime.datetime.utcnow()))

        cursor.executemany("""
            INSERT INTO news_embeddings (article_id, chunk_content, embedding)
            VALUES (%s, %s, %s);
        """, [(article_uuid, text, vec) for text, vec in chunks_with_vec])
        conn.commit()
        print(f"  [PG] 原文 + {len(chunks_with_vec)} 个向量切片入库成功")
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()


def main():
    init_sqlite()

    articles = json.loads(
        (Path(__file__).resolve().parent / "crawled/all_articles.json").read_text(encoding="utf-8")
    )

    for i, item in enumerate(articles, 1):
        url = item["url"]
        print(f"\n[{i}/{len(articles)}] {item['title'][:30]}...")

        if check_exists(url):
            print("  跳过（SQLite 已存在）")
            continue

        article_uuid = str(uuid.uuid4())
        chunks = split_chunks(item["content"])
        print(f"  切片: {len(chunks)} 块")

        chunks_with_vec = []
        failed = False
        for idx, chunk in enumerate(chunks, 1):
            try:
                vec = get_embedding(chunk)
                chunks_with_vec.append((chunk, vec))
            except Exception as e:
                print(f"  向量化失败 chunk {idx}: {e}")
                failed = True
                break
        if failed:
            continue

        try:
            save_to_sqlite(item, article_uuid)
            print("  [SQLite] 保存成功")
        except Exception as e:
            print(f"  [SQLite] 失败: {e}")
            continue

        try:
            save_to_pg(item, article_uuid, chunks_with_vec)
        except Exception as e:
            print(f"  [PG] 失败: {e}")


if __name__ == "__main__":
    main()
