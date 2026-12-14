import json

from langgraph.types import interrupt
from langchain_core.messages import HumanMessage, SystemMessage

from config import get_llm, TARGET_POSTINGS
from schemas import Clarification, SearchPlan
from state import AgentState
from tools import search_jobs


# Node 1: Understand the hiring request
def intake_node(state: AgentState):

    llm = get_llm().with_structured_output(Clarification)

    prompt = f"""
    You are a recruitment market research assistant.

    Hiring request: {state['user_request']}
    Previous questions: {state.get('questions', [])}
    User answers: {state.get('answers', [])}

    Extract the role, location, seniority,
    work type and currency.

    If the role or location is ambiguous,
    ask 1 to 3 targeted clarifying questions.

    Optional details do not require clarification.

    If the request is clear, set is_clear to true
    and return an empty questions list.
    """

    result = llm.invoke(prompt)

    return {
        "request": result.request,
        "is_clear": result.is_clear,
        "pending_questions": result.questions
    }


# Node 2: Human-in-the-loop clarification
def clarify_node(state: AgentState):

    questions = state["pending_questions"]

    answer = interrupt({
        "questions": questions
    })

    return {
        "questions": state.get("questions", []) + questions,
        "answers": state.get("answers", []) + [str(answer)]
    }


# Node 3: Generate a search plan
def plan_node(state: AgentState):

    llm = get_llm().with_structured_output(SearchPlan)

    prompt = f"""
    Create a job search plan for:

    {state['request'].model_dump_json()}

    Data source: Jobicy remote jobs API.

    Generate 1 to 3 relevant job title variants.

    Use a broad geographic filter supported by Jobicy,
    such as usa, canada, europe or apac.
    Use an empty location if no reliable filter exists.

    Never invent a city-level filter.

    Set max_days_old to 7.
    Set target_postings to {TARGET_POSTINGS}.

    Return the country code if known.
    """

    plan = llm.invoke(prompt)

    return {
        "search_plan": plan,
        "postings": [],
        "retry_count": 0,
        "errors": [],
        "assumptions": [
            "Jobicy covers remote job postings.",
            "Results represent a sample, not the full market.",
            "Regional filters do not establish city-level demand."
        ]
    }


# Node 4: Model-driven tool calling
def fetch_node(state: AgentState):

    llm = get_llm().bind_tools(
        [search_jobs],
        tool_choice="search_jobs"
    )

    plan = state["search_plan"]

    prompt = f"""
    Search plan:
    {plan.model_dump_json()}

    Retry number: {state.get('retry_count', 0)}

    Call search_jobs using a relevant title
    and the planned geographic filter.

    Use one page per call.
    Make exactly one tool call.
    """

    response = llm.invoke([
        SystemMessage(
            content="You are a job search agent. Use the provided tool."
        ),
        HumanMessage(content=prompt)
    ])

    jobs = {
        job["id"]: job
        for job in state.get("postings", [])
    }

    errors = list(state.get("errors", []))

    if not response.tool_calls:
        errors.append("Model did not request a search.")
    else:
        for call in response.tool_calls[:1]:

            if call["name"] != "search_jobs":
                continue

            args = dict(call["args"])
            args["pages"] = 1

            result = search_jobs.invoke(args)

            for job in result.get("jobs", []):
                jobs[job["id"]] = job

            errors.extend(result.get("errors", []))

    return {
        "postings": list(jobs.values()),
        "errors": errors
    }


# Node 5: Broaden the search
def broaden_node(state: AgentState):

    plan = state["search_plan"]
    retry = state.get("retry_count", 0) + 1

    titles = plan.titles

    if len(titles) > 1:
        titles = titles[1:] + titles[:1]

    updated_plan = plan.model_copy(
        update={"titles": titles}
    )

    return {
        "search_plan": updated_plan,
        "retry_count": retry,
        "assumptions": state.get("assumptions", []) + [
            f"Search broadened using title variants: retry {retry}."
        ]
    }