import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from Agent.tools.diversity_tool import diversify, evaluate_diversity

articles = [
    {"id": "1", "title": "AI 芯片性能提升", "content": "最新 AI 芯片性能大幅提升，功耗降低。", "source": "TechNews", "url": "https://example.com/1", "published_at": "2026-07-06", "category": "technology"},
    {"id": "2", "title": "AI 模型训练加速", "content": "AI 模型训练效率提升，时间缩短。", "source": "TechNews", "url": "https://example.com/2", "published_at": "2026-07-06", "category": "technology"},
    {"id": "3", "title": "AI 应用扩展", "content": "AI 在医疗、教育领域应用扩展。", "source": "TechNews", "url": "https://example.com/3", "published_at": "2026-07-06", "category": "technology"},
    {"id": "4", "title": "股市上涨", "content": "全球股市受降息影响上涨。", "source": "FinanceDaily", "url": "https://example.com/4", "published_at": "2026-07-06", "category": "finance"},
    {"id": "5", "title": "新能源汽车", "content": "新能源汽车销量创新高。", "source": "AutoWorld", "url": "https://example.com/5", "published_at": "2026-07-06", "category": "business"},
    {"id": "6", "title": "比特币大涨", "content": "比特币价格突破新高。", "source": "FinanceDaily", "url": "https://example.com/6", "published_at": "2026-07-06", "category": "finance"},
    {"id": "7", "title": "电商直播", "content": "电商直播带货创新纪录。", "source": "BusinessWeek", "url": "https://example.com/7", "published_at": "2026-07-06", "category": "business"},
]

print("=" * 60)
print("          推荐结果多样性保障算法演示")
print("=" * 60)
print()

print("📊 测试场景：相关性分数相近时的多样性效果")
print("   技术类文章: 相关性 8.0, 8.0, 8.0")
print("   金融类文章: 相关性 7.5, 7.5")
print("   商业类文章: 相关性 7.0, 7.0")
print()

relevance_scores = [8.0, 8.0, 8.0, 7.5, 7.0, 7.5, 7.0]

print("=" * 60)
print("1️⃣ 纯相关性排序（λ=1）")
print("=" * 60)
result_lambda_1 = diversify(articles, relevance_scores=relevance_scores, limit=4, lambda_param=1.0)
for i, art in enumerate(result_lambda_1):
    print(f"   [{i}] {art['title']} ({art['category']})")
div_score_l1, entropy_l1 = evaluate_diversity(result_lambda_1)
print(f"   多样性分数: {div_score_l1:.4f} | 类别数量: {len(set(a['category'] for a in result_lambda_1))}")
print()

print("=" * 60)
print("2️⃣ 启用多样性保障（λ=0.7）")
print("=" * 60)
result_lambda_07 = diversify(articles, relevance_scores=relevance_scores, limit=4, lambda_param=0.7)
for i, art in enumerate(result_lambda_07):
    print(f"   [{i}] {art['title']} ({art['category']})")
div_score_l07, entropy_l07 = evaluate_diversity(result_lambda_07)
print(f"   多样性分数: {div_score_l07:.4f} | 类别数量: {len(set(a['category'] for a in result_lambda_07))}")
print()

print("=" * 60)
print("3️⃣ 最大化多样性（λ=0）")
print("=" * 60)
result_lambda_0 = diversify(articles, relevance_scores=relevance_scores, limit=4, lambda_param=0.0)
for i, art in enumerate(result_lambda_0):
    print(f"   [{i}] {art['title']} ({art['category']})")
div_score_l0, entropy_l0 = evaluate_diversity(result_lambda_0)
print(f"   多样性分数: {div_score_l0:.4f} | 类别数量: {len(set(a['category'] for a in result_lambda_0))}")
print()

print("=" * 60)
print("4️⃣ 对比总结")
print("=" * 60)
print()

print(f"{'λ值':<6} {'结果':<60} {'多样性分数':<12} {'类别数'}")
print("-" * 100)
cats_l1 = [a['category'] for a in result_lambda_1]
print(f"{'1.0':<6} {', '.join(cats_l1):<60} {div_score_l1:<12.4f} {len(set(cats_l1))}")
cats_l07 = [a['category'] for a in result_lambda_07]
print(f"{'0.7':<6} {', '.join(cats_l07):<60} {div_score_l07:<12.4f} {len(set(cats_l07))}")
cats_l0 = [a['category'] for a in result_lambda_0]
print(f"{'0.0':<6} {', '.join(cats_l0):<60} {div_score_l0:<12.4f} {len(set(cats_l0))}")
print()

print("✅ 多样性保障效果验证:")
if div_score_l07 > div_score_l1:
    print("   ✓ λ=0.7 比 λ=1 的多样性分数更高")
if len(set(cats_l07)) >= len(set(cats_l1)):
    print("   ✓ λ=0.7 覆盖的类别数 >= λ=1")
if result_lambda_07[0]['id'] in [a['id'] for a in result_lambda_1[:2]]:
    print("   ✓ 相关性最高的文章仍然优先")
print()

print("=" * 60)
print("5️⃣ LangGraph 集成测试")
print("=" * 60)
print()

try:
    from src.agent.graph import build_graph
    
    graph = build_graph()
    initial = {
        "articles": [],
        "user_profile": {"user_id": "demo", "interest_embedding": [], "history": [], "feedback": {}},
        "query": None,
        "deep_dive_context": None,
    }
    
    result = graph.invoke(initial)
    diversified_articles = result["articles"]
    
    print(f"成功通过 LangGraph 流程处理了 {len(diversified_articles)} 篇文章")
    print("处理后的文章列表:")
    for i, art in enumerate(diversified_articles[:5]):
        print(f"   [{i}] {art['title']} ({art['category']}) | diversity_rank: {art.get('diversity_rank')}")
    
    div_score, entropy = evaluate_diversity(diversified_articles)
    print(f"\n   整体多样性分数: {div_score:.4f}")
    print(f"   类别熵值: {entropy:.4f}")
    print("\n✅ LangGraph 集成成功！")
except Exception as e:
    print(f"❌ LangGraph 集成测试失败: {e}")
    import traceback
    traceback.print_exc()

print()
print("=" * 60)
print("6️⃣ 运行单元测试")
print("=" * 60)
import subprocess
result = subprocess.run([sys.executable, "-m", "pytest", "tests/test_diversity.py", "-v", "--tb=short"], 
                       capture_output=True, text=True, cwd=".")
print(result.stdout[-3000:] if len(result.stdout) > 3000 else result.stdout)
if result.returncode == 0:
    print("\n✅ 所有测试通过！")
else:
    print("\n❌ 测试失败！")
