import json

from config import get_llm
from schemas import MarketBrief
from state import AgentState


def report_node(state: AgentState):

    analysis = state["analysis"]

    llm = get_llm().with_structured_output(MarketBrief)

    prompt = f"""
    You are a talent market research analyst.

    Hiring request:
    {state['request'].model_dump_json()}

    Verified market statistics:
    {json.dumps(analysis)}

    Questions:
    {state.get('questions', [])}

    Answers:
    {state.get('answers', [])}

    Search retries:
    {state.get('retry_count', 0)}

    Assumptions:
    {state.get('assumptions', [])}

    Errors:
    {state.get('errors', [])}

    Generate a structured talent market brief.

    Rules:
    - Never invent statistics, salaries or evidence IDs.
    - Use only the supplied analysis.
    - Include evidence counts and confidence tags.
    - If salary data is unavailable, return null.
    - Salary bands must use the supplied currency.
    - High confidence requires at least 30 supporting jobs.
    - Medium confidence requires at least 10.
    - Otherwise use Low confidence.
    - Jobicy covers remote jobs, not the entire market.
    - Posting volume does not establish candidate supply.
    - Hiring outlook is a tentative proxy, not a
      measured time-to-hire prediction.
    - Clearly disclose insufficient evidence.
    - Explain all limitations.
    """

    brief = llm.invoke(prompt)

    if analysis["relevant_count"] == 0:

        brief.hiring_outlook.status = "Insufficient data"

        brief.hiring_outlook.reason = (
            "Not enough verified job postings "
            "to assess hiring conditions."
        )

    if not analysis["salary"]["available"]:
        brief.recommendations.salary_band = None

    brief.run_notes.postings_analysed = analysis["relevant_count"]
    brief.run_notes.retries = state.get("retry_count", 0)
    brief.run_notes.questions = state.get("questions", [])
    brief.run_notes.answers = state.get("answers", [])

    return {
        "brief": brief,
        "markdown_report": generate_markdown(brief, state)
    }


def generate_markdown(brief, state):

    lines = [
        "# Talent Market Brief",
        "",
        "## Executive Summary",
        brief.summary,
        "",
        "## Market Insights"
    ]

    for insight in brief.insights:

        lines.extend([
            "",
            f"### {insight.category}",
            insight.finding,
            f"- Confidence: {insight.confidence}",
            f"- Supporting postings: {insight.evidence_count}",
            f"- Evidence IDs: {', '.join(insight.evidence_ids)}"
        ])

    rec = brief.recommendations

    lines.extend([
        "",
        "## Recommendations",
        f"- Suggested title: {rec.suggested_title}",
        f"- Salary band: {rec.salary_band or 'Insufficient data'}",
        f"- Top skills: {', '.join(rec.top_skills) or 'Insufficient data'}",
        "",
        "## Hiring Outlook",
        f"**{brief.hiring_outlook.status}**",
        brief.hiring_outlook.reason,
        "",
        "## Run Notes",
        f"- Postings fetched: {state['analysis']['fetched_count']}",
        f"- Postings classified: {state['analysis']['classified_count']}",
        f"- Relevant postings: {brief.run_notes.postings_analysed}",
        f"- Search retries: {brief.run_notes.retries}",
        "",
        "### Clarifying Questions",
        *[f"- {q}" for q in brief.run_notes.questions],
        "",
        "### User Answers",
        *[f"- {a}" for a in brief.run_notes.answers],
        "",
        "### Assumptions",
        *[f"- {a}" for a in brief.run_notes.assumptions],
        "",
        "### Limitations",
        *[f"- {x}" for x in brief.run_notes.limitations],
        "",
        "## Evidence Sources",
        "Job data provided by [Jobicy](https://jobicy.com)."
    ])

    relevant_ids = set(
        state["analysis"].get("relevant_ids", [])
    )

    for job in state.get("postings", []):

        if job["id"] in relevant_ids:
            lines.append(
                f"- [{job['id']}: {job['title']}]({job['url']})"
            )

    return "\n".join(lines)