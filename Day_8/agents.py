import logging
from typing import Literal, Optional
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langgraph.types import interrupt
from tools import (
    llm,
    openrouter_llm,
    groq_llm,
    SERVICES,
    get_service_price,
    check_operating_hours,
    search_knowledge,
    save_order,
)

log = logging.getLogger("team")


class CampaignOrder(BaseModel):
    """Structured campaign order passed from Sales & Support to Operations."""
    client_name: str = Field(description="Founder's full or first name")
    startup_name: str = Field(description="Startup product or company name")
    service: Literal[
        "viral hook generation",
        "short script writing",
        "storyboard generation",
        "voiceover synthesis",
        "auto subtitle karaoke",
        "vertical video assembly",
        "seo metadata pack",
    ] = Field(description="Selected marketing service strictly from catalogue")
    platform: Literal["YouTube Shorts", "Instagram Reels", "TikTok", "All"] = Field(
        description="Target short-form video platform"
    )
    qty: int = Field(description="Number of video units requested (use 1 if single unit)", ge=1)
    target_date: str = Field(description="Requested delivery or launch date")


class OrderCheck(BaseModel):
    complete: bool = Field(
        description="True ONLY if client_name, startup_name, valid service, platform, quantity, and target_date are ALL given"
    )
    order: Optional[CampaignOrder] = Field(default=None, description="Fill only when complete is True")


SALES_PROMPT = """You are Sales & Support for the AI Startup Marketing Agency (faceless 9:16 Shorts and Reels).
Use get_service_price, check_operating_hours, and search_knowledge; never guess prices, hours, or policies.
If information is missing from policies or services, say "I'll check with the agency owner."
If the founder wants to book an order, ensure you have: client name, startup name, service, platform, quantity, and target date; ask for anything missing.
When complete, state the total and note that owner approval is required before confirmation. Under 60 words."""

sales_agent = create_agent(
    model=llm,
    tools=[get_service_price, check_operating_hours, search_knowledge],
    system_prompt=SALES_PROMPT,
)

if openrouter_llm and groq_llm:
    checker = openrouter_llm.with_structured_output(OrderCheck).with_fallbacks(
        [groq_llm.with_structured_output(OrderCheck)]
    )
else:
    checker = llm.with_structured_output(OrderCheck)


def _has_valid_fields(o: CampaignOrder) -> bool:
    placeholders = {"", "unknown", "n/a", "none", "not specified"}
    return (
        o.client_name.strip().lower() not in placeholders
        and o.startup_name.strip().lower() not in placeholders
        and o.target_date.strip().lower() not in placeholders
    )


def sales(state: dict) -> dict:
    """Sales & Support: answer founder questions or extract a validated campaign draft."""
    result = sales_agent.invoke({"messages": [{"role": "user", "content": state["message"]}]})
    update = {
        "reply": result["messages"][-1].content,
        "done": state.get("done", []) + ["sales"],
    }

    check = checker.invoke([
        (
            "system",
            "Inspect the founder's message and determine whether ALL required order fields "
            "(client_name, startup_name, valid service, platform, qty, target_date) are explicitly present. "
            "Set complete=False for pure questions, greetings, or incomplete orders.",
        ),
        ("human", state["message"]),
    ])
    if check.complete and check.order and _has_valid_fields(check.order):
        o = check.order.model_dump()
        o["total_price"] = SERVICES[o["service"]] * o["qty"]
        update["order"] = o

    log.info("sales: order=%s", update.get("order"))
    return update


def marketing(state: dict) -> dict:
    """Marketing: draft promotional hooks, Reels ideas, or launch posts for the owner."""
    post = llm.invoke([
        (
            "system",
            "You write high-retention short-form social copy (YouTube Shorts / Reels hooks and launch captions) "
            "for the AI Startup Marketing Agency. Under 45 words. Never invent prices or guarantees the owner didn't provide.",
        ),
        ("human", state["message"]),
    ]).content
    log.info("marketing: draft post written")
    return {
        "post": post,
        "reply": "Draft content for you to review:\n" + post,
        "done": state.get("done", []) + ["marketing"],
    }


def owner_approval(state: dict) -> dict:
    """Pause the workflow until the owner explicitly approves or rejects the order."""
    decision = interrupt({"question": "Approve this campaign order?", "order": state["order"]})
    approved = str(decision).strip().lower() in ("yes", "y")
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved}


def operations(state: dict) -> dict:
    """Operations: record approved order to CSV and generate founder invoice."""
    o = state["order"]
    save_order(o)
    invoice = (
        f"INVOICE · AI Startup Marketing Agency\n"
        f"{o['client_name']} ({o['startup_name']}) · {o['qty']} x {o['service']} "
        f"[{o['platform']}] · due {o['target_date']}\nTotal: Rs {o['total_price']}"
    )
    log.info("operations: saved and invoiced Rs %s", o["total_price"])
    return {
        "invoice": invoice,
        "reply": f"Confirmed, {o['client_name']}!\n{invoice}",
        "done": state.get("done", []) + ["operations"],
    }


def decline(state: dict) -> dict:
    """Handle owner rejection politely without modifying saved orders."""
    log.info("decline: owner said no")
    return {
        "reply": "Sorry, we can't confirm this campaign order right now. The agency owner will contact you shortly."
    }
