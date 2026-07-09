# 知讯汇 Agent (A10)

智能新闻聚合与深度分析助手 —— 多源新闻采集 + 大语言模型驱动，提供搜索、去重、聚类与流式对话问答服务。

武汉大学 2024-SE-实训-35 项目。

---

## 功能特性

- **多源新闻采集** — 爬取机器之心、量子位等科技媒体，支持批量抓取与向量化存储
- **智能去重** — 基于 URL 归一化、TF-IDF 内容相似度的多策略去重
- **新闻聚类** — 支持按类别、TF-IDF 相似度、混合模式的新闻智能分组
- **AI 对话** — 集成大语言模型 (Groq)，支持自然语言驱动的工具调用
- **流式响应** — 后端 SSE 流式输出，前端实时渲染 AI 回复
- **用户系统** — 登录 / 注册页面 (后端接口待完成)

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Element Plus + Vue Router |
| 后端 | FastAPI + Uvicorn |
| AI | Groq API (OpenAI 兼容协议) |
| 数据库 | PostgreSQL + SQLite |
| 部署 | Docker Compose + Nginx + GitLab CI |

---

## 项目结构

```
a10/
├── README.md
├── 架构文档.md                # 系统架构详细说明
├── 需求文档.md                # 需求规格
├── 工作日志/                  # 团队开发日志
├── .gitlab-ci.yml             # CI/CD 配置
│
└── theNewStructure/           # 主体工程目录
    ├── docker-compose.yml     # 容器编排
    ├── backend/               # FastAPI 后端
    │   ├── main.py            # API 入口
    │   ├── security.py        # 安全模块
    │   └── src/
    │       ├── agent/         # LLM Agent
    │       └── tools/         # 搜索/去重/聚类工具
    ├── frontend/news_agent/   # Vue 3 前端
    │   ├── router/            # 前端路由
    │   ├── layouts/           # 布局组件
    │   └── pages/             # 页面 (chat/login/register)
    ├── db/                    # 数据层
    │   ├── postgreSQL/        # PG 初始化脚本
    │   ├── sqlite/            # SQLite ORM
    │   ├── 机器之心/          # 机器之心爬虫
    │   └── 量子位/           # 量子位爬虫
    └── nginx/                 # Nginx 反向代理
```

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 22+
- PostgreSQL 14+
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
DEEPSEEK_KEY=your_groq_api_key_here
BASE_URL=https://api.groq.com/openai/v1
```

### 3. 启动服务

**Docker Compose 一键启动（推荐）：**

```bash
cd theNewStructure
docker-compose up -d
```

**手动启动后端：**

```bash
cd theNewStructure/backend
python main.py
# → http://localhost:8000
```

**手动启动前端：**

```bash
cd theNewStructure/frontend/news_agent
npm install
npm run dev
# → http://localhost:5173
```

### 4. 访问应用

浏览器打开 `http://localhost:5173`，登录后进入聊天页面。

示例对话：
- "搜索最新的科技新闻"
- "帮我把这些新闻去重"
- "按内容聚成 3 类"

---

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 流式对话 (SSE)，支持 LLM 工具调用 |
| GET | `/api/articles?count=20` | 获取文章列表 |

---

## 团队

武汉大学 2024 软件工程实训第 35 组

---

## License

本项目为课程实训项目，仅供学习交流使用。
