from pydantic import BaseModel, Field
from typing import Literal, Optional


class HiringRequest(BaseModel):
    role: str = ""
    location: str = ""
    seniority: Optional[str] = None
    work_type: Optional[str] = None
    currency: Optional[str] = None


class Clarification(BaseModel):
    is_clear: bool
    questions: list[str] = Field(
        default_factory=list,
        max_length=3
    )
    request: HiringRequest


class SearchPlan(BaseModel):
    titles: list[str]
    location: str
    country: str
    max_days_old: int = 30
    target_postings: int = 50


class Insight(BaseModel):
    category: Literal["Demand", "Salary", "Skills"]
    finding: str
    confidence: Literal["High", "Medium", "Low"]
    evidence_count: int = Field(ge=0)
    evidence_ids: list[str] = Field(default_factory=list)


class Recommendations(BaseModel):
    suggested_title: str
    salary_band: Optional[str] = None
    top_skills: list[str]


class HiringOutlook(BaseModel):
    status: Literal[
        "Favourable",
        "Competitive",
        "Hard to fill",
        "Insufficient data"
    ]
    reason: str


class RunNotes(BaseModel):
    questions: list[str]
    answers: list[str]
    postings_analysed: int
    retries: int
    assumptions: list[str]
    limitations: list[str]


class MarketBrief(BaseModel):
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: HiringOutlook
    run_notes: RunNotes