import datetime
import uuid
from sqlalchemy import Column, String, Text, Float, Integer, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    """用户表 —— 存储用户账号信息与兴趣画像。"""

    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    nickname = Column(String(50), nullable=True)
    avatar_url = Column(String(255), nullable=True)
    interest_embedding = Column(Text, nullable=True)  # JSON 数组，由应用层序列化/反序列化
    preferences = Column(Text, nullable=True)  # JSON 字符串
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<User(id={self.id}, nickname={self.nickname})>"


class Article(Base):
    """文章表 —— 新闻文章及其经过 Agent 流水线处理后的全部元数据。"""

    __tablename__ = "articles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id = Column(String(128), nullable=True, comment="来源站内 ID，用于去重")
    title = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    source = Column(String(100), nullable=False, comment="来源媒体")
    url = Column(String(1024), nullable=False)
    published_at = Column(DateTime, nullable=True)
    fetched_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    category = Column(String(50), nullable=True, comment="AI 分类")
    summary = Column(Text, nullable=True, comment="AI 摘要")
    summary_model = Column(String(50), nullable=True)
    faithfulness_score = Column(Float, nullable=True)
    diversity_rank = Column(Integer, nullable=True)
    content_hash = Column(String(64), nullable=True, comment="正文 SHA256")
    title_fingerprint = Column(String(64), nullable=True, comment="标题 SimHash")
    status = Column(
        String(20),
        default="raw",
        nullable=False,
        comment="流水线状态: raw / classified / deduped / summarized / verified / diversified / recommended",
    )
    metadata_json = Column(Text, nullable=True, comment="扩展元数据 JSON")
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    # 关联
    tags = relationship("ArticleTag", back_populates="article", lazy="selectin")

    __table_args__ = (
        Index("idx_articles_source_source_id", "source", "source_id", unique=True),
        Index("idx_articles_content_hash", "content_hash", unique=True),
        Index("idx_articles_status_fetched", "status", "fetched_at"),
        Index("idx_articles_category_published", "category", "published_at"),
    )

    def __repr__(self):
        return f"<Article(id={self.id}, title={self.title[:30]})>"


class ArticleTag(Base):
    """文章-标签关联表，支持带权重的多标签标注。"""

    __tablename__ = "article_tags"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    article_id = Column(String(36), ForeignKey("articles.id", ondelete="CASCADE"), nullable=False)
    tag = Column(String(50), nullable=False)
    weight = Column(Float, default=1.0, nullable=False, comment="标签权重 0~1")

    # 关联
    article = relationship("Article", back_populates="tags")

    __table_args__ = (
        Index("idx_article_tags_article_tag", "article_id", "tag", unique=True),
        Index("idx_article_tags_tag", "tag"),
    )

    def __repr__(self):
        return f"<ArticleTag(article={self.article_id}, tag={self.tag})>"
