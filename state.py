from typing import TypedDict, Any
from schemas import HiringRequest, SearchPlan, MarketBrief


class AgentState(TypedDict, total=False):

    # User input
    user_request: str
    request: HiringRequest

    # Human-in-the-loop
    is_clear: bool
    questions: list[str]
    answers: list[str]
    pending_questions: list[str]

    # Search planning
    search_plan: SearchPlan

    # Job postings
    postings: list[dict[str, Any]]
    retry_count: int

    # Market analysis
    analysis: dict[str, Any]

    # Final output
    brief: MarketBrief
    markdown_report: str

    # Error handling
    errors: list[str]
    assumptions: list[str]