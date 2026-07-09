from typing import TypedDict, Any


class Article(TypedDict):
    id: str
    title: str
    content: str
    source: str
    url: str
    published_at: str
    category: str | None
    summary: str | None
    faithfulness_score: float | None
    diversity_rank: int | None


class UserProfile(TypedDict):
    user_id: str
    interest_embedding: list[float]
    history: list[str]
    feedback: dict[str, int]


class AgentState(TypedDict):
    articles: list[Article]
    user_profile: UserProfile
    query: str | None
    deep_dive_context: dict | None

    messages: list[dict]
    plan: str | None
    tool_calls: list[dict]
    tool_results: list[dict]
    evaluation: dict | None
    reflection: str | None
    iteration: int
    max_iterations: int
    final_response: str | None