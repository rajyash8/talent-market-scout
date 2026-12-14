from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from analysis import analyse_node
from report import report_node

from state import AgentState
from nodes import (
    intake_node,
    clarify_node,
    plan_node,
    fetch_node,
    broaden_node
)

from config import TARGET_POSTINGS, MAX_RETRIES


def route_intake(state: AgentState):

    if state.get("is_clear"):
        return "plan"

    return "clarify"


def route_fetch(state: AgentState):

    count = len(state.get("postings", []))
    retries = state.get("retry_count", 0)

    if count >= TARGET_POSTINGS:
        return "finish"

    if retries >= MAX_RETRIES:
        return "finish"

    return "broaden"


builder = StateGraph(AgentState)

builder.add_node("intake", intake_node)
builder.add_node("clarify", clarify_node)
builder.add_node("plan", plan_node)
builder.add_node("fetch", fetch_node)
builder.add_node("broaden", broaden_node)
builder.add_node("analyse", analyse_node)
builder.add_node("report", report_node)

builder.add_edge(START, "intake")

builder.add_conditional_edges(
    "intake",
    route_intake,
    {
        "plan": "plan",
        "clarify": "clarify"
    }
)

builder.add_edge("clarify", "intake")
builder.add_edge("plan", "fetch")

builder.add_conditional_edges(
    "fetch",
    route_fetch,
    {
        "finish": "analyse",
        "broaden": "broaden"
    }
)

builder.add_edge("broaden", "fetch")
builder.add_edge("analyse", "report")
builder.add_edge("report", END)

memory = MemorySaver()

agent = builder.compile(checkpointer=memory)