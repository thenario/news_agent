# Conventions

## 项目概述

A10 多源新闻聚合 Agent：自动采集多源新闻 → AI 分类 & 摘要 → 按兴趣推荐 → 支持追问深挖。
技术栈：LangGraph + Web Search + LLM 摘要生成 + 推荐算法 + Gradio。

### 禁止使用 AI 的三个模块（需手动实现）

| 模块 | 说明 |
|------|------|
| 新闻去重与聚类算法 | 基于文本相似度/向量聚类的去重逻辑，不可调用 LLM 判定 |
| 摘要忠实度校验 | 评估生成摘要与原文的一致性，需用统计/无监督方法 |
| 推荐结果多样性保障 | 在推荐列表中确保来源、主题、立场多样性，不可由 LLM 排序 |

---

## 代码风格

### Python
- **格式化**: 使用 `ruff` 格式化，line-length = 100
- **类型注解**: 所有函数签名必须包含类型注解（typing 标准库）
- **Docstring**: 仅对公开接口写 Google-style docstring；内部函数不写
  ```python
  def dedup_articles(articles: list[Article], threshold: float = 0.85) -> list[list[Article]]:
      """Cluster similar news articles by text similarity.

      Args:
          articles: List of deduplicated articles to cluster.
          threshold: Cosine similarity threshold for clustering.

      Returns:
          List of clusters, each cluster is a list of similar articles.
      """
  ```
- **State 定义**: LangGraph 的 State 使用 `TypedDict`，显式声明所有字段

### 命名规范
- 文件名: `snake_case.py`
- 类名: `PascalCase`
- 函数/变量: `snake_case`
- 常量: `UPPER_SNAKE_CASE`
- LangGraph 节点函数: 动词开头，如 `fetch_news`, `classify_article`
- LangGraph 图变量: `_graph` 后缀，如 `pipeline_graph`

### 项目结构
```
src/
  agent/          # LangGraph 图定义 + 节点函数
  collector/      # 新闻采集模块
  classifier/     # AI 分类逻辑
  summarizer/     # 摘要生成
  recommender/    # 推荐算法
  dedup/          # 去重与聚类（🚫 禁止 AI）
  faithfulness/   # 摘要忠实度校验（🚫 禁止 AI）
  diversity/      # 多样性保障（🚫 禁止 AI）
  ui/             # Gradio 界面
  models.py       # 核心数据模型
  config.py       # 配置
tests/
  unit/
  integration/
```

## Git 规范

### 分支策略
- `main` — 稳定分支，通过 MR 合入
- `feat/<short-desc>` — 功能开发
- `fix/<short-desc>` — 缺陷修复

### Commit Message
```
<type>(<scope>): <简短描述>

<可选详细说明>
```

类型: `feat` / `fix` / `refactor` / `test` / `docs` / `chore`
范围: `agent` / `collector` / `classifier` / `summarizer` / `recommender` / `dedup` / `faithfulness` / `diversity` / `ui` / `config`

示例:
```
feat(agent): add news fetching node with timeout retry
fix(dedup): correct cosine similarity normalization
```

### MR 要求
- 至少 1 人 Review 后方可合入
- MR 标题同 commit 规范
- 禁止使用 AI 的三个模块变更需人工重点审查

## 环境管理
- Python 3.12+
- 依赖声明在 `pyproject.toml`（使用 `uv` 管理）
- 锁定文件: `uv.lock`

## 测试要求
- 禁止 AI 的三个模块必须包含单元测试，覆盖率 ≥ 90%
- 其他模块覆盖率 ≥ 70%
- 使用 `pytest`，测试文件命名为 `test_*.py`
