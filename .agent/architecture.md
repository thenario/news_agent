# Architecture

## 系统总览

```
┌─────────────────────────────────────────────────────────┐
│                     Gradio UI                            │
│  新闻浏览  |  个性化推荐  |  追问深挖  |  反馈          │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│              LangGraph Agent Pipeline                    │
│                                                         │
│  fetch_news → classify → dedup → summarize              │
│                                       │                 │
│  recommend ← diversify ← faithfulness ←┘                │
│       │                                                 │
│       └──→ deep_dive (追问分支)                         │
└─────────────────────────────────────────────────────────┘
```

## 核心数据流

```
[新闻源 API/搜索]
     │
     ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│ fetch_news  │────►│ classify     │────►│ dedup       │
│ (采集节点)   │     │ (AI 分类)    │     │ (🚫手动聚类) │
└─────────────┘     └──────────────┘     └──────┬──────┘
                                                │
┌─────────────┐     ┌──────────────┐     ┌──────▼──────┐
│ recommend   │◄────│ diversify    │◄────│ faithfulness│◄────┐
│ (推荐排序)   │     │ (🚫多样性保障)│     │ (🚫忠实度   │     │
│             │     │              │     │  校验)      │     │
└──────┬──────┘     └──────────────┘     └─────────────┘     │
       │                                                     │
       ▼                                                     │
┌─────────────┐     ┌──────────────┐                        │
│ 用户推荐列表 │     │ deep_dive    │────────────────────────┘
│ (Gradio展示) │     │ (追问深挖)   │  (携带原文上下文)
└─────────────┘     └──────────────┘
```

## 组件职责

### 1. 采集层 (collector)
- 对接多个新闻源 API / RSS / 网页搜索
- 统一封装为 `Article` 数据模型
- 支持定时触发与手动刷新

### 2. LangGraph Pipeline (agent)

| 节点 | 输入 | 输出 | 技术方案 |
|------|------|------|----------|
| `fetch_news` | 用户兴趣/空 | `list[Article]` | Web Search API + RSS |
| `classify` | `list[Article]` | 带分类标签的 Articles | LLM 分类（主题/地域/立场） |
| `dedup` | 带标签 Articles | 去重后的 Articles | 🚫 手动实现：SimHash / 向量聚类 |
| `summarize` | 去重 Articles | 带摘要的 Articles | LLM 摘要生成（map-reduce） |
| `faithfulness` | 带摘要 Articles | 忠实度评分 | 🚫 手动实现：NER 重叠 / 统计对齐 |
| `diversify` | 排序候选 Articles | 重排序结果 | 🚫 手动实现：MMR / 类别配额 |
| `recommend` | 重排序结果 | 最终推荐列表 | 协同过滤 + 兴趣匹配 |
| `deep_dive` | 追问 + 原文 | 补充回答 | LLM + 原文上下文检索 |

### 3. 推荐引擎 (recommender)
- 用户兴趣画像构建（隐式反馈）
- 协同过滤 + 基于内容的混合推荐
- 调用 diversity 模块保障结果多样性

### 4. 界面层 (ui)
- Gradio 构建
- 页面：新闻流浏览、个性化推荐、追问对话框
- 反馈按钮（感兴趣/不感兴趣）

## 数据模型

```python
class Article(TypedDict):
    id: str
    title: str
    content: str
    source: str
    url: str
    published_at: datetime
    category: str | None       # classify 节点填充
    summary: str | None        # summarize 节点填充
    faithfulness_score: float | None  # faithfulness 节点填充
    diversity_rank: int | None        # diversify 节点填充

class UserProfile(TypedDict):
    user_id: str
    interest_embedding: list[float]
    history: list[str]         # 阅读过的 article_id 列表
    feedback: dict[str, int]   # article_id -> rating

class AgentState(TypedDict):
    articles: list[Article]
    user_profile: UserProfile
    query: str | None          # 当前追问
    deep_dive_context: dict | None
```

## 关键技术决策

| 决策 | 选择 | 理由 |
|------|------|------|
| Agent 框架 | LangGraph | 图编排天然适合分支/循环（追问深挖） |
| UI 框架 | Gradio | 快速原型，Python 原生，适合 demo |
| 包管理 | uv | 速度快于 pip/poetry |
| 手动模块语言 | Python + numpy/scipy | 与 AI 模块统一技术栈，便于集成 |
| 向量相似度 | cosine + Faiss (可选) | 适合去重聚类场景 |
