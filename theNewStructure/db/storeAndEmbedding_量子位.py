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
    # 1. 初始化数据库表结构
    init_sqlite()
    
    # 2. 这里是你的海量待处理 URL 列表（可以从文件读取或在代码中贴入）
    urls = [
    "https://www.qbitai.com/2026/07/445608.html",
    "https://www.qbitai.com/2026/07/445230.html",
    "https://www.qbitai.com/2026/07/444741.html",
    "https://www.qbitai.com/2026/07/443842.html",
    "https://www.qbitai.com/2026/06/438690.html",
    "https://www.qbitai.com/2026/07/445668.html",
    "https://www.qbitai.com/2026/07/445531.html",
    "https://www.qbitai.com/2026/07/445443.html",
    "https://www.qbitai.com/2026/07/445292.html",
    "https://www.qbitai.com/2026/07/445229.html",
    "https://www.qbitai.com/2026/07/445184.html",
    "https://www.qbitai.com/2026/07/445067.html",
    "https://www.qbitai.com/2026/07/444859.html",
    "https://www.qbitai.com/2026/07/444733.html",
    "https://www.qbitai.com/2026/07/444721.html",
    "https://www.qbitai.com/2026/07/444049.html",
    "https://www.qbitai.com/2026/07/444043.html",
    "https://www.qbitai.com/2026/07/443868.html",
    "https://www.qbitai.com/2026/07/443869.html",
    "https://www.qbitai.com/2026/07/443867.html",
    "https://www.qbitai.com/2026/07/443863.html",
    "https://www.qbitai.com/2026/07/443665.html",
    "https://www.qbitai.com/2026/07/443559.html",
    "https://www.qbitai.com/2026/07/443522.html",
    "https://www.qbitai.com/2026/07/443399.html",
    "https://www.qbitai.com/2026/07/441396.html",
    "https://www.qbitai.com/2026/07/442024.html",
    "https://www.qbitai.com/2026/07/442134.html",
    "https://www.qbitai.com/2026/07/442037.html",
    "https://www.qbitai.com/2026/07/442047.html",
    "https://www.qbitai.com/2026/07/443186.html",
    "https://www.qbitai.com/2026/07/443066.html",
    "https://www.qbitai.com/2026/07/442964.html",
    "https://www.qbitai.com/2026/07/443241.html",
    "https://www.qbitai.com/2026/07/442958.html",
    "https://www.qbitai.com/2026/07/442746.html",
    "https://www.qbitai.com/2026/07/442567.html",
    "https://www.qbitai.com/2026/07/442531.html",
    "https://www.qbitai.com/2026/07/442517.html",
    "https://www.qbitai.com/2026/07/442503.html",
    "https://www.qbitai.com/2026/07/442224.html",
    "https://www.qbitai.com/2026/07/442452.html",
    "https://www.qbitai.com/2026/07/442447.html",
    "https://www.qbitai.com/2026/07/442311.html",
    "https://www.qbitai.com/2026/07/442167.html",
    "https://www.qbitai.com/2026/07/442138.html",
    "https://www.qbitai.com/2026/07/442048.html",
    "https://www.qbitai.com/2026/07/442030.html",
    "https://www.qbitai.com/2026/07/442016.html",
    "https://www.qbitai.com/2026/07/441790.html",
    "https://www.qbitai.com/2026/07/441786.html",
    "https://www.qbitai.com/2026/07/441725.html",
    "https://www.qbitai.com/2026/07/441586.html",
    "https://www.qbitai.com/2026/07/441490.html",
    "https://www.qbitai.com/2026/07/441491.html",
    "https://www.qbitai.com/2026/07/441479.html",
    "https://www.qbitai.com/2026/07/441447.html",
    "https://www.qbitai.com/2026/07/441386.html",
    "https://www.qbitai.com/2026/07/441246.html",
    "https://www.qbitai.com/2026/07/441240.html",
    "https://www.qbitai.com/2026/07/441237.html",
    "https://www.qbitai.com/2026/07/441225.html",
    "https://www.qbitai.com/2026/07/441183.html",
    "https://www.qbitai.com/2026/07/441140.html",
    "https://www.qbitai.com/2026/07/441127.html",
    "https://www.qbitai.com/2026/07/441124.html",
    "https://www.qbitai.com/2026/07/441001.html",
    "https://www.qbitai.com/2026/07/440985.html",
    "https://www.qbitai.com/2026/06/440949.html",
    "https://www.qbitai.com/2026/06/440818.html",
    "https://www.qbitai.com/2026/06/440599.html",
    "https://www.qbitai.com/2026/06/440478.html",
    "https://www.qbitai.com/2026/06/440454.html",
    "https://www.qbitai.com/2026/06/440332.html",
    "https://www.qbitai.com/2026/06/440236.html",
    "https://www.qbitai.com/2026/06/440199.html",
    "https://www.qbitai.com/2026/06/440162.html",
    "https://www.qbitai.com/2026/06/440024.html",
    "https://www.qbitai.com/2026/06/439891.html",
    "https://www.qbitai.com/2026/06/439863.html",
    "https://www.qbitai.com/2026/06/439876.html",
    "https://www.qbitai.com/2026/06/439861.html",
    "https://www.qbitai.com/2026/06/439864.html",
    "https://www.qbitai.com/2026/06/440465.html",
    "https://www.qbitai.com/2026/06/439750.html",
    "https://www.qbitai.com/2026/06/439746.html",
    "https://www.qbitai.com/2026/06/439728.html",
    "https://www.qbitai.com/2026/06/439603.html",
    "https://www.qbitai.com/2026/06/439548.html",
    "https://www.qbitai.com/2026/06/439515.html",
    "https://www.qbitai.com/2026/06/439464.html",
    "https://www.qbitai.com/2026/06/439393.html",
    "https://www.qbitai.com/2026/06/439237.html",
    "https://www.qbitai.com/2026/06/439236.html",
    "https://www.qbitai.com/2026/06/439032.html",
    "https://www.qbitai.com/2026/06/438895.html",
    "https://www.qbitai.com/2026/06/438887.html",
    "https://www.qbitai.com/2026/06/438848.html",
    "https://www.qbitai.com/2026/06/438789.html",
    "https://www.qbitai.com/2026/06/438750.html",
    "https://www.qbitai.com/2026/06/438741.html",
    "https://www.qbitai.com/2026/06/438701.html",
    "https://www.qbitai.com/2026/06/438703.html",
    "https://www.qbitai.com/2026/06/438698.html",
    "https://www.qbitai.com/2026/06/438364.html",
    "https://www.qbitai.com/2026/06/438658.html",
    "https://www.qbitai.com/2026/06/438638.html",
    "https://www.qbitai.com/2026/06/438468.html",
    "https://www.qbitai.com/2026/06/438365.html",
    "https://www.qbitai.com/2026/06/439216.html",
    "https://www.qbitai.com/2026/06/438351.html",
    "https://www.qbitai.com/2026/06/438336.html",
    "https://www.qbitai.com/2026/06/438297.html",
    "https://www.qbitai.com/2026/06/438204.html",
    "https://www.qbitai.com/2026/06/438179.html",
    "https://www.qbitai.com/2026/06/438174.html",
    "https://www.qbitai.com/2026/06/438166.html",
    "https://www.qbitai.com/2026/06/438198.html",
    "https://www.qbitai.com/2026/06/438157.html",
    "https://www.qbitai.com/2026/06/437853.html",
    "https://www.qbitai.com/2026/06/437833.html",
    "https://www.qbitai.com/2026/06/437834.html",
    "https://www.qbitai.com/2026/06/437734.html",
    "https://www.qbitai.com/2026/06/437838.html",
    "https://www.qbitai.com/2026/06/437698.html",
    "https://www.qbitai.com/2026/06/432494.html",
    "https://www.qbitai.com/2026/06/437694.html",
    "https://www.qbitai.com/2026/06/437672.html",
    "https://www.qbitai.com/2026/06/437503.html",
    "https://www.qbitai.com/2026/06/437425.html",
    "https://www.qbitai.com/2026/06/437381.html",
    "https://www.qbitai.com/2026/06/437382.html",
    "https://www.qbitai.com/2026/06/437340.html",
    "https://www.qbitai.com/2026/06/437489.html",
    "https://www.qbitai.com/2026/06/437330.html",
    "https://www.qbitai.com/2026/06/440630.html",
    "https://www.qbitai.com/2026/06/437317.html",
    "https://www.qbitai.com/2026/06/437308.html",
    "https://www.qbitai.com/2026/06/437249.html",
    "https://www.qbitai.com/2026/06/437235.html",
    "https://www.qbitai.com/2026/06/437198.html",
    "https://www.qbitai.com/2026/06/437141.html",
    "https://www.qbitai.com/2026/06/437041.html",
    "https://www.qbitai.com/2026/06/437023.html",
    "https://www.qbitai.com/2026/06/436996.html",
    "https://www.qbitai.com/2026/06/436980.html",
    "https://www.qbitai.com/2026/06/436966.html",
    "https://www.qbitai.com/2026/06/436864.html",
    "https://www.qbitai.com/2026/06/436842.html",
    "https://www.qbitai.com/2026/06/436813.html",
    "https://www.qbitai.com/2026/06/436758.html",
    "https://www.qbitai.com/2026/06/436802.html",
    "https://www.qbitai.com/2026/06/436751.html",
    "https://www.qbitai.com/2026/06/436740.html",
    "https://www.qbitai.com/2026/06/436674.html",
    "https://www.qbitai.com/2026/06/436698.html",
    "https://www.qbitai.com/2026/06/436518.html",
    "https://www.qbitai.com/2026/06/436517.html",
    "https://www.qbitai.com/2026/06/436477.html",
    "https://www.qbitai.com/2026/06/436468.html",
    "https://www.qbitai.com/2026/06/436456.html",
    "https://www.qbitai.com/2026/06/436435.html",
    "https://www.qbitai.com/2026/06/436223.html",
    "https://www.qbitai.com/2026/06/436224.html",
    "https://www.qbitai.com/2026/06/436213.html",
    "https://www.qbitai.com/2026/06/436211.html",
    "https://www.qbitai.com/2026/06/436171.html",
    "https://www.qbitai.com/2026/06/436160.html",
    "https://www.qbitai.com/2026/06/436509.html",
    "https://www.qbitai.com/2026/06/436498.html",
    "https://www.qbitai.com/2026/06/436148.html",
    "https://www.qbitai.com/2026/06/436138.html",
    "https://www.qbitai.com/2026/06/436134.html",
    "https://www.qbitai.com/2026/06/436130.html",
    "https://www.qbitai.com/2026/06/436110.html",
    "https://www.qbitai.com/2026/06/436085.html",
    "https://www.qbitai.com/2026/06/436082.html",
    "https://www.qbitai.com/2026/06/436077.html",
    "https://www.qbitai.com/2026/06/436073.html",
    "https://www.qbitai.com/2026/06/435953.html",
    "https://www.qbitai.com/2026/06/435950.html",
    "https://www.qbitai.com/2026/06/435931.html",
    "https://www.qbitai.com/2026/06/435882.html",
    "https://www.qbitai.com/2026/06/435873.html",
    "https://www.qbitai.com/2026/06/435859.html",
    "https://www.qbitai.com/2026/06/435853.html",
    "https://www.qbitai.com/2026/06/435861.html",
    "https://www.qbitai.com/2026/06/435848.html",
    "https://www.qbitai.com/2026/06/435841.html",
    "https://www.qbitai.com/2026/06/435817.html",
    "https://www.qbitai.com/2026/06/435804.html",
    "https://www.qbitai.com/2026/06/435802.html",
    "https://www.qbitai.com/2026/06/435574.html",
    "https://www.qbitai.com/2026/06/435558.html",
    "https://www.qbitai.com/2026/06/435531.html",
    "https://www.qbitai.com/2026/06/435520.html",
    "https://www.qbitai.com/2026/06/435483.html",
    "https://www.qbitai.com/2026/06/435455.html",
    "https://www.qbitai.com/2026/06/435394.html",
    "https://www.qbitai.com/2026/06/435339.html",
    "https://www.qbitai.com/2026/06/435321.html",
    "https://www.qbitai.com/2026/06/435196.html",
    "https://www.qbitai.com/2026/06/435192.html",
    "https://www.qbitai.com/2026/06/433717.html",
    "https://www.qbitai.com/2026/06/435105.html",
    "https://www.qbitai.com/2026/06/434774.html",
    "https://www.qbitai.com/2026/06/434761.html",
    "https://www.qbitai.com/2026/06/434733.html",
    "https://www.qbitai.com/2026/06/434571.html",
    "https://www.qbitai.com/2026/06/434558.html",
    "https://www.qbitai.com/2026/06/434317.html",
    "https://www.qbitai.com/2026/06/434316.html",
    "https://www.qbitai.com/2026/06/434326.html",
    "https://www.qbitai.com/2026/06/434298.html",
    "https://www.qbitai.com/2026/06/434267.html",
    "https://www.qbitai.com/2026/06/434268.html",
    "https://www.qbitai.com/2026/06/434225.html",
    "https://www.qbitai.com/2026/06/434196.html",
    "https://www.qbitai.com/2026/06/433956.html",
    "https://www.qbitai.com/2026/06/433832.html",
    "https://www.qbitai.com/2026/06/433798.html",
    "https://www.qbitai.com/2026/06/433516.html",
    "https://www.qbitai.com/2026/06/433731.html",
    "https://www.qbitai.com/2026/06/433682.html",
    "https://www.qbitai.com/2026/06/433590.html",
    "https://www.qbitai.com/2026/06/433565.html",
    "https://www.qbitai.com/2026/06/433560.html",
    "https://www.qbitai.com/2026/06/433517.html",
    "https://www.qbitai.com/2026/06/433508.html",
    "https://www.qbitai.com/2026/06/433478.html",
    "https://www.qbitai.com/2026/06/433066.html",
    "https://www.qbitai.com/2026/06/432747.html",
    "https://www.qbitai.com/2026/06/432735.html",
    "https://www.qbitai.com/2026/06/432631.html",
    "https://www.qbitai.com/2026/06/432587.html",
    "https://www.qbitai.com/2026/06/432489.html",
    "https://www.qbitai.com/2026/06/432425.html",
    "https://www.qbitai.com/2026/06/432581.html",
    "https://www.qbitai.com/2026/06/432417.html",
    "https://www.qbitai.com/2026/06/432084.html",
    "https://www.qbitai.com/2026/06/432062.html",
    "https://www.qbitai.com/2026/06/432055.html",
    "https://www.qbitai.com/2026/06/431931.html",
    "https://www.qbitai.com/2026/06/431694.html",
    "https://www.qbitai.com/2026/06/431499.html",
    "https://www.qbitai.com/2026/06/431487.html",
    "https://www.qbitai.com/2026/06/431401.html",
    "https://www.qbitai.com/2026/06/431371.html",
    "https://www.qbitai.com/2026/06/431287.html",
    "https://www.qbitai.com/2026/06/431349.html",
    "https://www.qbitai.com/2026/06/431186.html",
    "https://www.qbitai.com/2026/06/431056.html",
    "https://www.qbitai.com/2026/06/431045.html",
    "https://www.qbitai.com/2026/06/431033.html",
    "https://www.qbitai.com/2026/06/431027.html",
    "https://www.qbitai.com/2026/06/430757.html",
    "https://www.qbitai.com/2026/06/431014.html",
    "https://www.qbitai.com/2026/06/430758.html",
    "https://www.qbitai.com/2026/06/430752.html",
    "https://www.qbitai.com/2026/06/429968.html",
    "https://www.qbitai.com/2026/06/429711.html",
    "https://www.qbitai.com/2026/06/429349.html",
    "https://www.qbitai.com/2026/06/429294.html",
    "https://www.qbitai.com/2026/06/429285.html",
    "https://www.qbitai.com/2026/06/429192.html",
    "https://www.qbitai.com/2026/06/429186.html",
    "https://www.qbitai.com/2026/06/429130.html",
    "https://www.qbitai.com/2026/06/429117.html",
    "https://www.qbitai.com/2026/06/428954.html",
    "https://www.qbitai.com/2026/06/428942.html",
    "https://www.qbitai.com/2026/06/428933.html",
    "https://www.qbitai.com/2026/06/428790.html",
    "https://www.qbitai.com/2026/06/428791.html",
    "https://www.qbitai.com/2026/06/428778.html",
    "https://www.qbitai.com/2026/06/428648.html",
    "https://www.qbitai.com/2026/06/428752.html",
    "https://www.qbitai.com/2026/06/428703.html",
    "https://www.qbitai.com/2026/06/431050.html",
    "https://www.qbitai.com/2026/06/428435.html",
    "https://www.qbitai.com/2026/06/428407.html",
    "https://www.qbitai.com/2026/06/428335.html",
    "https://www.qbitai.com/2026/06/428092.html",
    "https://www.qbitai.com/2026/06/428003.html",
    "https://www.qbitai.com/2026/06/427922.html",
    "https://www.qbitai.com/2026/06/428413.html",
    "https://www.qbitai.com/2026/06/428331.html",
    "https://www.qbitai.com/2026/06/427810.html",
    "https://www.qbitai.com/2026/06/430764.html",
    "https://www.qbitai.com/2026/06/427760.html",
    "https://www.qbitai.com/2026/06/427754.html",
    "https://www.qbitai.com/2026/06/427729.html",
    "https://www.qbitai.com/2026/06/427730.html",
    "https://www.qbitai.com/2026/06/427472.html",
    "https://www.qbitai.com/2026/06/427541.html",
    "https://www.qbitai.com/2026/06/427530.html",
    "https://www.qbitai.com/2026/06/427516.html",
    "https://www.qbitai.com/2026/06/427231.html",
    "https://www.qbitai.com/2026/06/427332.html",
    "https://www.qbitai.com/2026/06/427238.html",
    "https://www.qbitai.com/2026/06/427141.html",
    "https://www.qbitai.com/2026/06/427142.html",
    "https://www.qbitai.com/2026/05/427104.html",
    "https://www.qbitai.com/2026/05/427005.html",
    "https://www.qbitai.com/2026/05/426991.html",
    "https://www.qbitai.com/2026/05/426984.html"
]
    
    length = len(urls)
    if length == 0:
        print("[提示] 待处理的 URL 队列为空。")
        return

    scraper = QbitaiScraper()
    print(f"\n================ 开始批量爬取与向量化任务 (共 {length} 篇) ================")
    
    # 【修复】使用 enumerate 正确获取文章的索引 index（从 0 开始）
    for index, url in enumerate(urls):
        print(f"\n-------------------------------------------------------------")
        print(f"【进度提示】正在处理第 {index + 1}/{length} 篇")
        print(f"【当前目标】{url}")
        
        # ─── 逻辑 1：爬取前快速去重预检 ───
        # 【修复】这里必须检查当前的 `url`，而不是死守 `test_url`
        if check_article_exists(url):
            # 【核心修改】用 continue 替代 return！当前存在就直接跳过，去处理队列中的下一条！
            print(f"[去重跳过] 该 URL 已存在于 SQLite 本地库中。跳过，准备下一条...")
            continue

        # 使用大 try 包裹整篇文章的处理流程，防止单篇文章崩溃导致整个批处理任务死掉
        try:
            # ─── 逻辑 2：网页抓取 ───
            article_data = scraper.scrape_article(url)
            if not article_data:
                print(" -> [错误] 未获取到网页数据，跳过该篇文章。")
                continue

            # ─── 逻辑 3：爬取后真实 URL 复检（防止301/302重定向造成的重复） ───
            if check_article_exists(article_data['url']):
                print(f"[去重跳过] 抓取到的真实跳转 URL ({article_data['url']}) 已存在。跳过...")
                continue

            # ─── 逻辑 4：文本切片 ───
            article_uuid = str(uuid.uuid4())
            full_content = article_data['content']
            
            # 滑动窗口切片（每块800字，重叠150字）
            chunks = split_text_into_chunks(full_content, chunk_size=800, overlap=150)
            print(f" -> [文本切片] 文章共 {len(full_content)} 字，切分为 {len(chunks)} 个小文本块。")

            # ─── 逻辑 5：循环请求阿里百炼获取向量 ───
            chunks_with_embeddings = []
            chunk_failed = False
            
            for idx, chunk in enumerate(chunks, 1):
                try:
                    # 打印每块的详细进度
                    # print(f"    -> 正在向量化第 {idx}/{len(chunks)} 块（{len(chunk)} 字）...")
                    embedding_vector = get_embedding(chunk)
                    chunks_with_embeddings.append((chunk, embedding_vector))
                except Exception as chunk_err:
                    print(f" -> [大模型错误] 向量化第 {idx} 块时失败: {chunk_err}")
                    chunk_failed = True
                    break # 这一篇的某个切片碎了，立刻中断当前篇的向量化，不折腾阿里接口了
            
            if chunk_failed:
                print(" -> [跳过文章] 向量化流程中途失败，放弃双库写入，保护数据库免受污染。")
                continue

            # ─── 逻辑 6：双库数据落盘 ───
            
            # 1. 写入本地 SQLite 事务
            db_session = SessionLocal()
            sqlite_success = False
            try:
                save_to_sqlite(db_session, article_data, article_uuid)
                sqlite_success = True
            except Exception as e:
                print(f" -> [SQLite 错误] 保存元数据失败: {e}")
                db_session.rollback()
            finally:
                db_session.close()

            # 2. 批量写入 Docker PostgreSQL（只有 SQLite 存成功了，才写向量库，确保一致性）
            if sqlite_success:
                try:
                    save_to_postgresql_bulk(article_data, article_uuid, chunks_with_embeddings)
                    print(f"【成功】文章 [{article_data['title'][:15]}...] 向量及原文完美双库同步完成！")
                except Exception as pg_err:
                    print(f" -> [PostgreSQL 错误] 写入失败: {pg_err}")
            else:
                print(" -> [跳过] 由于 SQLite 写入未成功，放弃向 PostgreSQL 存入向量。")

        except Exception as main_err:
            # 终极保底：捕获未知异常（比如网络瞬间断开、未知的数据结构损坏等）
            print(f"❌ [严重异常] 处理该篇文章时发生未捕获错误: {main_err}。程序正在抢救并强制尝试下一条...")
            continue

    print(f"\n================ 批量任务全部处理完毕 (共 {length} 篇) ================")

if __name__ == "__main__":
    main()