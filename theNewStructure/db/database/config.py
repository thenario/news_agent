from pydantic_settings import BaseSettings


class DBSettings(BaseSettings):
    """数据库连接配置，优先从环境变量读取，开发环境默认使用 SQLite。"""

    database_url: str = "sqlite:///./news_agent.db"
    database_echo: bool = False
    database_pool_size: int = 10
    database_max_overflow: int = 20

    class Config:
        env_file = ".env"
        extra = "ignore"
