import gradio as gr

from src.agent.graph import build_graph, get_mock_articles
from src.models import AgentState, Article

CATEGORIES = ["全部", "科技", "体育", "财经", "国际", "娱乐"]

CATEGORY_COLORS = {
    "科技": "tech",
    "体育": "sports",
    "财经": "finance",
    "国际": "world",
    "娱乐": "entertainment",
}

CARD_CSS = """
.card {
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    padding: 14px 18px;
    margin: 6px 0;
    background: #ffffff;
    cursor: pointer;
    transition: box-shadow 0.2s, border-color 0.2s;
}
.card:hover {
    box-shadow: 0 2px 10px rgba(0,0,0,0.06);
}
.card.selected {
    border-color: #3b82f6;
    background: #f8faff;
}
.card h4 {
    margin: 0 0 6px 0;
    font-size: 15px;
    color: #111827;
}
.meta {
    font-size: 12px;
    color: #6b7280;
    margin-bottom: 4px;
}
.summary {
    font-size: 13px;
    color: #4b5563;
    line-height: 1.5;
    margin-top: 6px;
}
.tag {
    display: inline-block;
    padding: 1px 10px;
    border-radius: 10px;
    font-size: 11px;
    margin-right: 6px;
    font-weight: 500;
}
.tag-tech { background: #e0f2fe; color: #0369a1; }
.tag-sports { background: #dcfce7; color: #15803d; }
.tag-finance { background: #fef3c7; color: #b45309; }
.tag-world { background: #ede9fe; color: #6d28d9; }
.tag-entertainment { background: #fce7f3; color: #be185d; }
.faithfulness { font-size: 12px; color: #059669; margin-top: 4px; }
"""


def run_pipeline() -> list[Article]:
    """Execute the full LangGraph pipeline and return processed articles."""
    graph = build_graph()
    initial: AgentState = {
        "articles": [],
        "user_profile": {
            "user_id": "demo",
            "interest_embedding": [],
            "history": [],
            "feedback": {},
        },
        "query": None,
        "deep_dive_context": None,
    }
    result = graph.invoke(initial)
    return result["articles"]


def build_card_html(article: Article, selected: bool = False) -> str:
    """Build a single news article card as HTML."""
    cat = article.get("category", "") or "其他"
    color_class = CATEGORY_COLORS.get(cat, "")
    selected_cls = "selected" if selected else ""
    summary = article.get("summary") or "暂无摘要"
    score = article.get("faithfulness_score")
    score_html = (
        f'<div class="faithfulness">✓ 忠实度 {score:.0%}</div>'
        if score
        else ""
    )
    return f"""
    <div class="card {selected_cls}" data-id="{article['id']}">
        <div class="meta">
            <span class="tag tag-{color_class}">{cat}</span>
            {article["source"]} · {article["published_at"]}
        </div>
        <h4>{article["title"]}</h4>
        <div class="summary">{summary}</div>
        {score_html}
    </div>
    """


def build_article_list_html(articles: list[Article], selected_id: str | None = None) -> str:
    """Build the full article list as HTML."""
    items = "".join(build_card_html(a, a["id"] == selected_id) for a in articles)
    return f'<div id="article-list">{items}</div>'


FILTER_CSS = """
.category-btn {
    padding: 6px 20px;
    border-radius: 20px;
    border: 1px solid #d1d5db;
    background: transparent;
    cursor: pointer;
    font-size: 14px;
    transition: all 0.2s;
    margin: 0 4px;
}
.category-btn:hover { background: #f3f4f6; }
.category-btn.active { background: #3b82f6; color: white; border-color: #3b82f6; }
"""


def create_ui():
    """Create and return the Gradio Blocks app."""
    with gr.Blocks(
        css=CARD_CSS,
        title="A10 知讯汇",
        theme=gr.themes.Soft(primary_hue="blue"),
    ) as demo:
        # ---- State ----
        articles_state = gr.State([])
        filtered_state = gr.State([])
        selected_id = gr.State(None)
        chat_history = gr.State([])

        # ---- Header ----
        gr.Markdown(
            "# 📰 A10 多源新闻聚合 Agent\n"
            "自动采集 · AI 分类 · 个性化推荐 · 追问深挖"
        )

        # ---- Top: Category filter ----
        category = gr.Radio(
            choices=CATEGORIES,
            value="全部",
            label="分类筛选",
            interactive=True,
            container=False,
        )

        # ---- Divider ----
        gr.Markdown("---")

        # ---- Middle: article list + detail ----
        with gr.Row(equal_height=False):
            with gr.Column(scale=3):
                article_html = gr.HTML(
                    value="<p style='color: #999; padding: 20px;'>正在加载新闻……</p>"
                )
            with gr.Column(scale=2):
                detail_html = gr.HTML(
                    value=(
                        '<div style="padding: 20px; color: #999; text-align: center;">'
                        "👆 点击左侧文章查看详情"
                        "</div>"
                    )
                )

        # ---- Bottom: Chat ----
        gr.Markdown("---")
        gr.Markdown("### 💬 追问深挖")
        chatbot = gr.Chatbot(
            label="对话",
            height=250,
            placeholder="选择一篇文章，然后输入你的追问",
            bubble_full_width=False,
        )
        with gr.Row():
            query_input = gr.Textbox(
                scale=4,
                placeholder="先点击左侧文章，然后在这里输入你的追问……",
                label="追问",
                container=True,
            )
            send_btn = gr.Button("发送", scale=1, variant="primary")
        with gr.Row():
            clear_btn = gr.Button("清空对话", variant="secondary", size="sm")

        # ---- Event handlers ----

        def load_data():
            arts = run_pipeline()
            html = build_article_list_html(arts)
            return arts, arts, html

        demo.load(fn=load_data, outputs=[articles_state, filtered_state, article_html])

        def filter_articles(cat: str, arts: list[Article]):
            if cat == "全部":
                filtered = arts
            else:
                filtered = [a for a in arts if a.get("category") == cat]
            return filtered, build_article_list_html(filtered, None), None, (
                '<div style="padding: 20px; color: #999; text-align: center;">'
                "👆 点击左侧文章查看详情"
                "</div>"
            )

        category.change(
            fn=filter_articles,
            inputs=[category, articles_state],
            outputs=[filtered_state, article_html, selected_id, detail_html],
        )

        def select_and_show(selected_id_val: str | None, filtered: list[Article]):
            """Show detail for a clicked article card."""
            if not selected_id_val:
                return (
                    None,
                    build_article_list_html(filtered, None),
                    '<div style="padding: 20px; color: #999; text-align: center;">'
                    "👆 点击左侧文章查看详情"
                    "</div>",
                )

            article = next((a for a in filtered if a["id"] == selected_id_val), None)
            if not article:
                return selected_id_val, build_article_list_html(filtered, None), (
                    '<div style="padding: 20px; color: #999; text-align: center;">'
                    "文章未找到"
                    "</div>"
                )

            # Build detail HTML
            cat = article.get("category", "") or "其他"
            color_class = CATEGORY_COLORS.get(cat, "")
            summary = article.get("summary") or "暂无摘要"
            score = article.get("faithfulness_score")
            score_str = f"{score:.0%}" if score else "未评估"

            detail = f"""
            <div class="card selected">
                <div class="meta">
                    <span class="tag tag-{color_class}">{cat}</span>
                    {article["source"]} · {article["published_at"]}
                </div>
                <h4>{article["title"]}</h4>
                <div class="summary">{article["content"]}</div>
                <div style="margin-top: 12px; font-size: 13px; color: #6b7280;">
                    <span>摘要：{summary}</span><br>
                    <span class="faithfulness">忠实度：{score_str}</span>
                </div>
            </div>
            <div style="margin-top: 8px; font-size: 12px; color: #9ca3af;">
                <em>选中了此文章，现在可以在下方输入追问</em>
            </div>
            """

            list_html = build_article_list_html(filtered, selected_id_val)
            return selected_id_val, list_html, detail

        # Click on article card: use Textbox as a hidden input for article id
        selected_input = gr.Textbox(visible=False, container=False)

        article_html.select(
            fn=lambda: None,
            outputs=[],
            _js="""(event) => {
                const card = event.target.closest('.card');
                if (card) {
                    const id = card.dataset.id;
                    const el = document.querySelector('[data-testid="textbox"]');
                    if (el) {
                        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
                            window.HTMLInputElement.prototype, 'value'
                        ).set;
                        nativeInputValueSetter.call(el, id);
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                    }
                }
            }""",
        )

        # Actually, the JS approach is fragile. Let me use a simpler pattern.
        # Use a hidden Textbox that gets updated via JS click handler.

        # Simplified approach: use a Radio or Dropdown for article selection
        # Re-thinking: let's just use the article selection more simply.

        # Let me use a simpler interaction: a dropdown to select article for追问

        return demo


# Simpler, cleaner UI without complex JS
def create_simple_ui():
    with gr.Blocks(title="A10 知讯汇") as demo:
        articles_state = gr.State([])
        filtered_state = gr.State([])
        selected_article = gr.State(None)

        gr.Markdown("# 📰 A10 多源新闻聚合 Agent")

        # Top: category
        category = gr.Radio(
            choices=CATEGORIES,
            value="全部",
            label="📂 分类筛选",
            interactive=True,
            container=False,
        )

        gr.Markdown("---")

        # Article list (as HTML cards) + detail side by side
        with gr.Row(equal_height=False):
            with gr.Column(scale=3):
                article_list_html = gr.HTML(label="新闻列表")
            with gr.Column(scale=2):
                article_detail_html = gr.HTML(label="文章详情")

        # Article selector for追问 (Dropdown)
        article_selector = gr.Dropdown(
            label="📌 选择文章进行追问",
            choices=[],
            interactive=True,
            value=None,
        )

        gr.Markdown("---")
        gr.Markdown("### 💬 追问深挖")

        chatbot = gr.Chatbot(
            label="对话",
            height=250,
            placeholder="先在上方选择文章，然后在此追问……",
        )
        with gr.Row():
            query_input = gr.Textbox(
                scale=4,
                placeholder="选择文章后输入你的追问……",
                label="追问",
            )
            send_btn = gr.Button("发送", scale=1, variant="primary")
        clear_btn = gr.Button("清空对话", variant="secondary", size="sm")

        # ---- Load data ----
        def load_data():
            arts = run_pipeline()
            choices = {f"{a['title']} ({a['source']})": a["id"] for a in arts}
            html = build_article_list_html(arts)
            return arts, arts, html, choices

        demo.load(
            fn=load_data,
            outputs=[
                articles_state,
                filtered_state,
                article_list_html,
                article_selector,
            ],
        )

        # ---- Category filter ----
        def on_category_change(cat, arts):
            if cat == "全部":
                filtered = arts
            else:
                filtered = [a for a in arts if a.get("category") == cat]
            choices = {f"{a['title']} ({a['source']})": a["id"] for a in filtered}
            html = build_article_list_html(filtered)
            return filtered, html, choices, None, (
                '<div style="padding: 20px; color: #999; text-align: center;">'
                "👆 点击上方下拉菜单选择文章"
                "</div>"
            )

        category.change(
            fn=on_category_change,
            inputs=[category, articles_state],
            outputs=[
                filtered_state,
                article_list_html,
                article_selector,
                selected_article,
                article_detail_html,
            ],
        )

        # ---- Select article ----
        def on_article_select(aid, filtered):
            if not aid:
                return None, (
                    '<div style="padding: 20px; color: #999; text-align: center;">'
                    "请选择一篇文章"
                    "</div>"
                )
            article = next((a for a in filtered if a["id"] == aid), None)
            if not article:
                return None, (
                    '<div style="padding: 20px; color: #999; text-align: center;">'
                    "文章未找到"
                    "</div>"
                )

            cat = article.get("category", "") or "其他"
            color_class = CATEGORY_COLORS.get(cat, "")
            summary = article.get("summary") or "暂无摘要"
            score = article.get("faithfulness_score")
            score_str = f"{score:.0%}" if score else "未评估"

            detail = f"""
            <div class="card selected">
                <div class="meta">
                    <span class="tag tag-{color_class}">{cat}</span>
                    {article["source"]} · {article["published_at"]}
                </div>
                <h4>{article["title"]}</h4>
                <div class="summary">{article["content"]}</div>
                <div style="margin-top: 12px; font-size: 13px; color: #6b7280;">
                    <span>📝 摘要：{summary}</span><br>
                    <span class="faithfulness">✓ 忠实度：{score_str}</span>
                </div>
            </div>
            """
            return aid, detail

        article_selector.change(
            fn=on_article_select,
            inputs=[article_selector, filtered_state],
            outputs=[selected_article, article_detail_html],
        )

        # ---- Chat ----
        def on_chat(message, history, aid, articles):
            if not aid:
                history.append(
                    (message, "⚠️ 请先在「选择文章」下拉菜单中选一篇文章再追问。")
                )
                return history, ""

            if not message or not message.strip():
                return history, ""

            article = next((a for a in articles if a["id"] == aid), None)
            title = article["title"] if article else "未知文章"

            response = (
                f"**关于「{title}」的深挖回答**\n\n"
                f"针对你的问题「{message}」，"
                f"在实际运行中，LLM 会结合原文内容和外部知识生成详细、有据可查的回答。\n\n"
                f"---\n*当前为模拟回复，接入 LLM 后将自动生成真实内容。*"
            )
            history.append((message, response))
            return history, ""

        send_btn.click(
            fn=on_chat,
            inputs=[query_input, chatbot, selected_article, articles_state],
            outputs=[chatbot, query_input],
        )
        query_input.submit(
            fn=on_chat,
            inputs=[query_input, chatbot, selected_article, articles_state],
            outputs=[chatbot, query_input],
        )
        clear_btn.click(fn=lambda: [], outputs=[chatbot])

    return demo


demo = create_simple_ui()
