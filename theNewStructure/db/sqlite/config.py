from pydantic_settings import BaseSettings
from pathlib import Path

_SQLITE_DIR = Path(__file__).resolve().parent
_DB_PATH = _SQLITE_DIR / "news_agent.db"


class DBSettings(BaseSettings):
    """数据库连接配置，优先从环境变量读取，开发环境默认使用 SQLite。"""

    database_url: str = f"sqlite:///{_DB_PATH.as_posix()}"
    
    database_echo: bool = False
    database_pool_size: int = 10
    database_max_overflow: int = 20

    class Config:
        env_file = ".env"
        extra = "ignore"