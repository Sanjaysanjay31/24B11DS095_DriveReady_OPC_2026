from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from tools import llm, openrouter_llm, groq_llm, SERVICES, save_order


class CampaignOrder(BaseModel):
    """Structured marketing campaign order passed from Sales & Support to Operations."""
    client_name: str = Field(description="Founder's full or first name explicitly stated in the message", min_length=1)
    startup_name: str = Field(description="Startup product or company name explicitly stated in the message", min_length=1)
    service: Literal[
        "viral hook generation",
        "short script writing",
        "storyboard generation",
        "voiceover synthesis",
        "auto subtitle karaoke",
        "vertical video assembly",
        "seo metadata pack",
    ] = Field(description="Marketing service strictly from the catalogue")
    platform: Literal["YouTube Shorts", "Instagram Reels", "TikTok", "All"] = Field(
        description="Target video platform"
    )
    qty: int = Field(description="Number of video units requested (1 if single unit)", ge=1)
    target_date: str = Field(description="Requested delivery or launch date explicitly stated in the message", min_length=1)


class MarketingState(TypedDict, total=False):
    message: str
    order: dict
    approved: bool
    reply: str


if openrouter_llm and groq_llm:
    extractor = openrouter_llm.with_structured_output(CampaignOrder).with_fallbacks(
        [groq_llm.with_structured_output(CampaignOrder)]
    )
else:
    extractor = llm.with_structured_output(CampaignOrder)


def sales(state: MarketingState) -> dict:
    """Sales & Support: extract and validate a draft campaign order."""
    order = extractor.invoke([
        (
            "system",
            "Extract the campaign order strictly from the founder's message. "
            "Never invent missing client names, startups, services, or dates.",
        ),
        ("human", state["message"]),
    ])
    for field_val in (order.client_name, order.startup_name, order.target_date):
        cleaned = field_val.strip().lower()
        if not cleaned or cleaned in ("unknown", "n/a", "none", "not specified"):
            raise ValueError(f"Missing required detail: '{field_val}'")

    total_price = SERVICES[order.service] * order.qty
    return {"order": {**order.model_dump(), "total_price": total_price}}


def owner_approval(state: MarketingState) -> dict:
    """Pause workflow and wait for founder/owner yes/no approval."""
    decision = interrupt({"question": "Approve this campaign order?", "order": state["order"]})
    return {"approved": str(decision).strip().lower() in ("yes", "y")}


def operations(state: MarketingState) -> dict:
    """Operations: persist approved order to disk only after explicit owner confirmation."""
    o = state["order"]
    save_order(o)
    return {
        "reply": (
            f"Confirmed, {o['client_name']} ({o['startup_name']})! "
            f"{o['qty']} x {o['service']} for {o['platform']} by {o['target_date']}, "
            f"Total: Rs {o['total_price']}."
        )
    }


def decline(state: MarketingState) -> dict:
    """Politely inform the founder when an order is declined."""
    return {"reply": "Sorry, we can't confirm this campaign order right now. The agency owner will contact you shortly."}


def after_approval(state: MarketingState) -> str:
    return "operations" if state["approved"] else "decline"


builder = StateGraph(MarketingState)
builder.add_node("sales", sales)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)

builder.add_edge(START, "sales")
builder.add_edge("sales", "owner_approval")
builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)
builder.add_edge("operations", END)
builder.add_edge("decline", END)

graph = builder.compile(checkpointer=InMemorySaver())
