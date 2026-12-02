import json
import logging
from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from tools import llm, openrouter_llm, groq_llm
from agents import sales, marketing, owner_approval, operations, decline

log = logging.getLogger("team")


class TeamState(TypedDict, total=False):
    message: str      # written by: app.py          read by: supervisor, sales, marketing
    reply: str        # written by: active agent    read by: app.py
    order: dict       # written by: sales ONLY      read by: owner_approval, operations
    approved: bool    # written by: owner_approval  read by: supervisor, after_approval
    invoice: str      # written by: operations ONLY read by: app.py
    post: str         # written by: marketing ONLY  read by: owner / app.py
    done: list        # appended by: each agent     read by: supervisor
    next: str         # written by: supervisor ONLY read by: conditional edge


class Decision(BaseModel):
    next: Literal["marketing", "sales", "operations", "FINISH"]
    reason: str = Field(description="One short reason for the routing decision")


SUPERVISOR_PROMPT = """You manage the AI Startup Marketing Agency team. Choose who works next.
- marketing: the OWNER asks for a post, hook, reel idea, or promo draft (messages starting with "Owner:").
- sales: a FOUNDER/CUSTOMER asks a question (prices, hours, policies) or submits an order.
- operations: a complete order exists (has_order is true) and hasn't been processed yet.
- FINISH: the request has been fully handled.
Each worker acts at most once per request."""

if openrouter_llm and groq_llm:
    decider = openrouter_llm.with_structured_output(Decision).with_fallbacks(
        [groq_llm.with_structured_output(Decision)]
    )
else:
    decider = llm.with_structured_output(Decision)


def supervisor(state: TeamState) -> dict:
    """Coordinate workflow execution using deterministic rules first, then LLM judgement."""
    done = state.get("done", [])
    if "approved" in state:
        nxt, why = "FINISH", "order handled"
    elif "marketing" in done:
        nxt, why = "FINISH", "content drafted"
    elif "sales" in done and not state.get("order"):
        nxt, why = "FINISH", "founder answered"
    else:
        summary = {"message": state["message"], "done": done, "has_order": "order" in state}
        d = decider.invoke([("system", SUPERVISOR_PROMPT), ("human", json.dumps(summary))])
        nxt, why = d.next, d.reason

    log.info("supervisor -> %s (%s)", nxt, why)
    return {"next": nxt}


def route(state: TeamState) -> str:
    return state["next"]


def after_approval(state: TeamState) -> str:
    return "operations" if state["approved"] else "decline"


builder = StateGraph(TeamState)
for name, fn in [
    ("supervisor", supervisor),
    ("sales", sales),
    ("marketing", marketing),
    ("owner_approval", owner_approval),
    ("operations", operations),
    ("decline", decline),
]:
    builder.add_node(name, fn)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges(
    "supervisor",
    route,
    {
        "sales": "sales",
        "marketing": "marketing",
        "operations": "owner_approval",  # operations ALWAYS goes through owner_approval
        "FINISH": END,
    },
)
builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)
for worker in ["sales", "marketing", "operations", "decline"]:
    builder.add_edge(worker, "supervisor")

graph = builder.compile(checkpointer=InMemorySaver())
