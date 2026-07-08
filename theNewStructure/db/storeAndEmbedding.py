import os
import uuid
import datetime
import psycopg2
from pgvector.psycopg2 import register_vector
from dotenv import load_dotenv

# 阿里百炼兼容 OpenAI 协议
from openai import OpenAI

from sql.models import Article, Base
from sql.connection import SessionLocal, engine
from scraper.scraper_量子位 import QbitaiScraper

# 加载环境变量
load_dotenv()

# 初始化阿里百炼客户端
ali_client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url=os.getenv("BASE_URL")
)

def init_sqlite():
    """初始化 SQLite 数据库表结构"""
    Base.metadata.create_all(bind=engine)
    print("[SQLite] 表结构初始化完成")

def check_article_exists(url: str) -> bool:
    """检查 SQLite 数据库中是否已存在该 URL 的文章"""
    db_session = SessionLocal()
    try:
        exists = db_session.query(Article).filter(Article.url == url).first() is not None
        return exists
    except Exception as e:
        print(f"[SQLite] 检查文章唯一性时异常: {e}")
        return False
    finally:
        db_session.close()

def split_text_into_chunks(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """
    【新增】滑动窗口切片算法
    将长文章切分为指定大小的文本块，overlap 代表相邻块之间的重叠字数（防止切断上下文语义）
    """
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        # 每次移动：块大小 - 重叠大小
        start += (chunk_size - overlap)
        
        # 如果剩下的一点点不够一个满的 chunk 移动了，就直接结束
        if start >= text_len - overlap:
            break
            
    # 补漏：如果最后还有剩下的一小段没加进来，把它加上
    if start < text_len:
        chunks.append(text[start:])
        
    return [c.strip() for c in chunks if c.strip()]

def get_embedding(text: str) -> list[float]:
    """调用阿里百炼获取单个文本块的 1536 维向量"""
    # 强制做一次安全检查
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise ValueError("环境变量中未检测到 DASHSCOPE_API_KEY，请检查 .env 文件！")
        
    try:
        response = ali_client.embeddings.create(
            input=text,
            model=os.getenv("MODEL_NAME")
        )
        embedding = response.data[0].embedding
        return embedding
    except Exception as e:
        print(f"[阿里百炼] 向量化调用失败: {e}")
        raise e

def save_to_sqlite(db_session, article_data, article_uuid):
    """步骤 1：使用 SQLAlchemy 存入本地 SQLite (存一份完整的原文元数据)"""
    try:
        pub_time = datetime.datetime.strptime(article_data['publish_time'], "%Y/%m/%d %H:%M")
    except Exception:
        pub_time = datetime.datetime.utcnow()

    new_article = Article(
        id=article_uuid,
        title=article_data['title'],
        content=article_data['content'],
        source="QbitAI",
        url=article_data['url'],
        published_at=pub_time,
        status="raw"
    )
    
    db_session.add(new_article)
    db_session.commit()
    print(f"[SQLite] 完整原文元数据保存成功，ID: {article_uuid}")

def save_to_postgresql_bulk(article_data, article_uuid, chunks_with_embeddings):
    """步骤 2 & 3：将原文存入 original_news，并将切片及向量批量存入 news_embeddings"""
    conn_params = {
        "host": "localhost",
        "port": 5432,
        "user": "news_admin",
        "password": "MySecurePassword2026",
        "dbname": "news_agent_db"
    }
    
    conn = None
    try:
        conn = psycopg2.connect(**conn_params)
        register_vector(conn)
        cursor = conn.cursor()

        # 1. 插入到 original_news 表（原文表）
        insert_news_sql = """
            INSERT INTO original_news (id, title, content, url, publish_time)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (url) DO NOTHING;
        """
        cursor.execute(insert_news_sql, (
            article_uuid, 
            article_data['title'], 
            article_data['content'], 
            article_data['url'], 
            datetime.datetime.utcnow()
        ))

        # 2. 批量插入到 news_embeddings 表（向量切片表）
        insert_vector_sql = """
            INSERT INTO news_embeddings (article_id, chunk_content, embedding)
            VALUES (%s, %s, %s);
        """
        # 使用 executemany 批量入库，速度飞快
        cursor.executemany(insert_vector_sql, [
            (article_uuid, chunk_text, embedding_vector) 
            for chunk_text, embedding_vector in chunks_with_embeddings
        ])

        conn.commit()
        print(f"[PostgreSQL] 成功保存 1 篇原文以及 {len(chunks_with_embeddings)} 个知识向量切片！")
        
    except Exception as e:
        print(f"[PostgreSQL] 数据库操作失败: {e}")
    finally:
        if conn:
            cursor.close()
            conn.close()

def main():
    init_sqlite()
    
    scraper = QbitaiScraper()
    test_url = "https://www.qbitai.com/2026/07/445531.html"
    print(f"\n--- 开始爬取任务: {test_url} ---")
    
    # 爬取前预检
    if check_article_exists(test_url):
        print(f"[去重跳过] 目标 URL 已存在于本地数据库中，放弃本次任务。")
        return

    article_data = scraper.scrape_article(test_url)
    if not article_data:
        print("未获取到数据，流程终止。")
        return

    # 爬取后复检
    if check_article_exists(article_data['url']):
        print(f"[去重跳过] 抓取到的真实 URL 已存在，放弃保存。")
        return

    article_uuid = str(uuid.uuid4())
    full_content = article_data['content']

    # 【核心改动 1】：对整篇长文章进行切片处理（每块800字，相邻块重叠150字防止语义割裂）
    chunks = split_text_into_chunks(full_content, chunk_size=800, overlap=150)
    print(f"[文本切片] 文章共 {len(full_content)} 字，成功切分为 {len(chunks)} 个小文本块。")

    # 【核心改动 2】：循环对每个文本块获取向量
    chunks_with_embeddings = []
    try:
        for idx, chunk in enumerate(chunks, 1):
            print(f" -> 正在向量化第 {idx}/{len(chunks)} 块（长 {len(chunk)} 字）...")
            embedding_vector = get_embedding(chunk)
            chunks_with_embeddings.append((chunk, embedding_vector))
    except Exception:
        print("向量化中途失败，放弃两库写入，保护 SQLite 免受垃圾数据污染。")
        return

    # 4. 所有的切片向量全部成功拿到后，依次安全写入双库
    db_session = SessionLocal()
    try:
        save_to_sqlite(db_session, article_data, article_uuid)
    except Exception as e:
        print(f"[SQLite] 报错: {e}")
        db_session.rollback()
        return
    finally:
        db_session.close()

    # 批量保存到 PostgreSQL
    save_to_postgresql_bulk(article_data, article_uuid, chunks_with_embeddings)

if __name__ == "__main__":
    main()