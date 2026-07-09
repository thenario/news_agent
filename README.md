# 知讯汇 Agent (A10)

智能新闻聚合与深度分析助手 —— 自动采集多源新闻，结合大语言模型提供搜索、去重、聚类与对话问答服务。

武汉大学 2024-SE-实训-35 项目。

---

## 功能特性

- **多源新闻采集** — 异步爬虫自动抓取新浪、澎湃、网易、凤凰等主流新闻源，支持 RSS 订阅
- **智能去重** — 基于 URL 指纹、布隆过滤器、TF-IDF 内容相似度的多级去重
- **新闻聚类** — 支持按类别、TF-IDF 内容相似度、混合模式对新闻进行智能分组
- **AI 对话** — 集成大语言模型，支持自然语言搜索新闻、去重、聚类等工具调用
- **流式响应** — 后端 SSE 流式输出，前端实时渲染 AI 回复

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Element Plus |
| 后端 | FastAPI + Uvicorn |
| AI | Groq API (OpenAI 兼容协议) |
| 数据库 | PostgreSQL（API 服务）+ SQLite（爬虫本地存储） |
| 爬虫 | aiohttp 异步爬虫 + 多源解析器 |
| 部署 | Docker + Nginx 反向代理 + GitLab CI |

---

## 项目结构

```
a10/
├── theNewStructure/
│   ├── backend/                  # FastAPI 后端
│   │   ├── main.py               # API 入口
│   │   ├── requirements.txt      # Python 依赖
│   │   └── src/
│   │       ├── agent/            # LLM Agent（工具调用 + 对话）
│   │       ├── collector/        # 新闻爬虫系统
│   │       │   ├── parsers/      # 各新闻源解析器
│   │       │   ├── downloader/   # HTTP 客户端 + UA 池 + 限速
│   │       │   ├── deduplicator/ # 布隆过滤器 + 指纹去重
│   │       │   ├── storage/      # SQLite 存储层
│   │       │   └── scheduler/    # 定时调度
│   │       ├── database/         # PostgreSQL ORM 层
│   │       └── tools/            # 搜索/去重/聚类工具
│   ├── frontend/news_agent/      # Vue 3 前端
│   ├── db/postgreSQL/            # 数据库初始化脚本
│   └── nginx/                    # Nginx 配置 + Dockerfile
└── tests/                        # 测试文件
```

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 22+
- PostgreSQL 14+（或仅用 SQLite 做爬虫存储）
- Git

### 1. 克隆项目

```bash
git clone http://csgitlab.whu.edu.cn/2025-2026-3-advancedprograming/2024-se-35-agent/2024-se-35-agent.git
cd 2024-se-35-agent
```

### 2. 后端配置

```bash
cd theNewStructure/backend

# 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

在项目根目录创建 `.env` 文件：

```env
# Groq API 密钥（必填）
DEEPSEEK_KEY=your_groq_api_key_here

# Groq API 地址
BASE_URL=https://api.groq.com/openai/v1
```

### 3. 数据库初始化

**PostgreSQL**（API 服务使用）：

```bash
# 创建数据库
createdb -U postgres news_agent_db

# 初始化表结构
python -c "from src.database.config import engine, Base; Base.metadata.create_all(engine)"
```

**SQLite**（爬虫本地存储，开箱即用，无需额外配置）。

### 4. 启动服务

**启动后端 API：**

```bash
cd theNewStructure/backend
python main.py
# 服务运行在 http://localhost:8000
```

**启动爬虫（独立运行）：**

```bash
cd theNewStructure/backend
python -m src.collector.main
```

**启动前端开发服务器：**

```bash
cd theNewStructure/frontend/news_agent
npm install
npm run dev
# 开发服务器运行在 http://localhost:5173
```

### 5. 访问应用

浏览器打开 `http://localhost:5173`，即可在聊天界面与 AI 新闻助手对话。

示例对话：
- "搜索最新的科技新闻"
- "帮我把这些新闻去重"
- "把搜索到的新闻按内容聚成 3 类"

---

## Docker 部署

```bash
# 构建 Nginx 镜像
cd theNewStructure/nginx
docker build -t news-nginx .

# 运行
docker run -d -p 80:80 news-nginx
```

---

## 运行测试

```bash
cd theNewStructure/backend

# 运行爬虫相关测试
pytest tests/ -v

# 运行去重聚类测试
pytest tests/test_dedup_cluster.py -v
```

---

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 流式对话（SSE），支持工具调用 |
| GET | `/api/articles?count=20` | 获取数据库中最新的 N 篇文章 |

---

## 团队

武汉大学 2024 软件工程实训第 35 组

---

## License

本项目为课程实训项目，仅供学习交流使用。
